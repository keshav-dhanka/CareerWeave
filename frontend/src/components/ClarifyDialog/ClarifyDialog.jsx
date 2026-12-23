import React, { useEffect, useMemo, useRef, useState } from 'react';
import { X, Plus, Check } from 'lucide-react';
import './ClarifyDialog.css';

const EDUCATION_OPTIONS = [
  'High school',
  'Diploma',
  "Bachelor's degree",
  "Master's degree",
  'Self-taught',
  'Bootcamp / online courses',
  'Working professional',
];

const MAX_SKILLS = 30;
const FOCUSABLE = 'button, input, [href], select, textarea, [tabindex]:not([tabindex="-1"])';

/**
 * "Tell us more" dialog. Shown when the first prompt lacked information the AI needs.
 *
 * `info` comes from the server: { missing: ['role' | 'skills' | 'education'], target_role, suggested_skills }.
 * Only the missing sections are shown, and the optional ones can be skipped.
 * `onSubmit` receives { target_role?, skills: string[], education? }.
 */
const ClarifyDialog = ({ info, onSubmit, onCancel }) => {
  const missing = info?.missing || [];
  const needsRole = missing.includes('role');
  const needsSkills = missing.includes('skills');
  const needsEducation = missing.includes('education');

  const [role, setRole] = useState('');
  const [skills, setSkills] = useState([]);
  const [customSkill, setCustomSkill] = useState('');
  const [beginner, setBeginner] = useState(false);
  const [skillsSkipped, setSkillsSkipped] = useState(false);
  const [education, setEducation] = useState('');
  const [educationSkipped, setEducationSkipped] = useState(false);
  const firstFieldRef = useRef(null);
  const dialogRef = useRef(null);

  const roleLabel = info?.target_role || role.trim() || 'your goal';
  // De-duplicate (case-insensitive) in case the server ever sends repeats: duplicates would share one toggle.
  const suggestions = useMemo(() => {
    const seen = new Set();
    return (info?.suggested_skills || []).filter((s) => {
      const key = s.trim().toLowerCase();
      if (!key || seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }, [info]);
  const allSkillChips = useMemo(() => {
    const extra = skills.filter((s) => !suggestions.some((x) => x.toLowerCase() === s.toLowerCase()));
    return [...suggestions, ...extra];
  }, [suggestions, skills]);

  // Keyboard accessibility: focus moves into the dialog, Tab stays inside it, Esc closes it, and focus
  // returns to whatever opened it (the prompt box) when it closes.
  useEffect(() => {
    const opener = document.activeElement;
    firstFieldRef.current?.focus();
    const onKeyDown = (e) => {
      if (e.key === 'Escape') {
        onCancel();
        return;
      }
      if (e.key !== 'Tab' || !dialogRef.current) return;
      const focusable = [...dialogRef.current.querySelectorAll(FOCUSABLE)].filter((el) => !el.disabled);
      if (focusable.length === 0) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => {
      window.removeEventListener('keydown', onKeyDown);
      if (opener instanceof HTMLElement && document.contains(opener)) opener.focus();
    };
  }, [onCancel]);

  const isSelected = (skill) => skills.some((s) => s.toLowerCase() === skill.toLowerCase());

  const toggleSkill = (skill) => {
    setBeginner(false);
    setSkillsSkipped(false);
    setSkills((prev) => {
      if (prev.some((s) => s.toLowerCase() === skill.toLowerCase())) {
        return prev.filter((s) => s.toLowerCase() !== skill.toLowerCase());
      }
      return prev.length >= MAX_SKILLS ? prev : [...prev, skill];
    });
  };

  const addCustomSkill = () => {
    const typed = customSkill.trim().slice(0, 60);
    if (!typed) return;
    // Typing the name of a suggestion selects that suggestion instead of creating a look-alike chip.
    const value = suggestions.find((x) => x.toLowerCase() === typed.toLowerCase()) || typed;
    if (!isSelected(value)) toggleSkill(value);
    setCustomSkill('');
  };

  const chooseBeginner = () => {
    setBeginner((prev) => !prev);
    setSkillsSkipped(false);
    setSkills([]);
  };

  const skillsResolved = !needsSkills || skills.length > 0 || beginner || skillsSkipped;
  const roleResolved = !needsRole || role.trim().length >= 2;
  const canSubmit = skillsResolved && roleResolved;

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!canSubmit) return;
    const details = { skills: needsSkills ? skills : [] };
    if (needsRole) details.target_role = role.trim();
    if (needsEducation && !educationSkipped && education) details.education = education;
    onSubmit(details);
  };

  return (
    <div className="cd-overlay" onMouseDown={(e) => { if (e.target === e.currentTarget) onCancel(); }}>
      <form ref={dialogRef} className="cd-dialog" role="dialog" aria-modal="true" aria-labelledby="cd-title" aria-describedby="cd-desc" onSubmit={handleSubmit}>
        <button type="button" className="cd-close" aria-label="Close" onClick={onCancel}>
          <X size={18} />
        </button>

        <div className="cd-header">
          <h2 id="cd-title">Let&apos;s tailor your roadmap</h2>
          <p id="cd-desc">
            {needsRole
              ? 'Tell us a little more so we can build the right path for you.'
              : <>A few details will make your <strong>{roleLabel}</strong> roadmap much more accurate.</>}
          </p>
        </div>

        <div className="cd-body">
          {needsRole && (
            <section className="cd-section">
              <h3>What role do you want to reach?</h3>
              <input
                ref={firstFieldRef}
                className="cd-input"
                type="text"
                maxLength={100}
                placeholder="e.g. Content Creator, Data Analyst"
                value={role}
                onChange={(e) => setRole(e.target.value)}
              />
            </section>
          )}

          {needsSkills && (
            <section className="cd-section">
              <div className="cd-section-head">
                <h3>Which of these do you already know?</h3>
                <button
                  type="button"
                  className={`cd-skip ${skillsSkipped ? 'is-active' : ''}`}
                  onClick={() => { setSkillsSkipped((v) => !v); setBeginner(false); setSkills([]); }}
                >
                  {skillsSkipped ? 'Skipped' : 'Skip'}
                </button>
              </div>
              <div className={`cd-chips ${skillsSkipped ? 'is-disabled' : ''}`}>
                {allSkillChips.map((skill) => (
                  <button
                    key={skill}
                    type="button"
                    aria-pressed={isSelected(skill)}
                    className={`cd-chip ${isSelected(skill) ? 'is-selected' : ''}`}
                    onClick={() => toggleSkill(skill)}
                    disabled={skillsSkipped}
                  >
                    {isSelected(skill) && <Check size={13} aria-hidden="true" />}
                    {skill}
                  </button>
                ))}
                <button
                  type="button"
                  aria-pressed={beginner}
                  className={`cd-chip cd-chip--beginner ${beginner ? 'is-selected' : ''}`}
                  onClick={chooseBeginner}
                  disabled={skillsSkipped}
                >
                  {beginner && <Check size={13} aria-hidden="true" />}
                  I&apos;m just starting out
                </button>
              </div>
              <div className="cd-add">
                <input
                  ref={needsRole ? null : firstFieldRef}
                  className="cd-input"
                  type="text"
                  maxLength={60}
                  placeholder="Add your own skill and press Enter"
                  value={customSkill}
                  disabled={skillsSkipped}
                  onChange={(e) => setCustomSkill(e.target.value)}
                  onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addCustomSkill(); } }}
                />
                <button type="button" className="cd-add-btn" onClick={addCustomSkill} disabled={skillsSkipped || !customSkill.trim()} aria-label="Add skill">
                  <Plus size={16} />
                </button>
              </div>
            </section>
          )}

          {needsEducation && (
            <section className="cd-section">
              <div className="cd-section-head">
                <h3>
                  Your education <span className="cd-optional">(optional)</span>
                </h3>
                <button
                  type="button"
                  className={`cd-skip ${educationSkipped ? 'is-active' : ''}`}
                  onClick={() => { setEducationSkipped((v) => !v); setEducation(''); }}
                >
                  {educationSkipped ? 'Skipped' : 'Skip'}
                </button>
              </div>
              <div className={`cd-chips ${educationSkipped ? 'is-disabled' : ''}`}>
                {EDUCATION_OPTIONS.map((option) => (
                  <button
                    key={option}
                    type="button"
                    aria-pressed={education === option}
                    className={`cd-chip ${education === option ? 'is-selected' : ''}`}
                    onClick={() => setEducation((prev) => (prev === option ? '' : option))}
                    disabled={educationSkipped}
                  >
                    {education === option && <Check size={13} aria-hidden="true" />}
                    {option}
                  </button>
                ))}
              </div>
            </section>
          )}
        </div>

        <div className="cd-footer">
          <button type="button" className="cd-btn cd-btn--ghost" onClick={onCancel}>Cancel</button>
          <button type="submit" className="cd-btn cd-btn--primary" disabled={!canSubmit}>
            Generate my roadmap
          </button>
        </div>
      </form>
    </div>
  );
};

export default ClarifyDialog;
