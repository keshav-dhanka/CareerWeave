import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Check, ChevronDown, ChevronRight, Sparkles } from 'lucide-react';
import { AI_MODELS } from '../../data/models';
import { fetchModelCatalog } from '../../services/models';
import './ModelPicker.css';

/**
 * Compact model selector with a primary list and a "More models" submenu.
 * Controlled: pass the selected model id as `value` and receive the new id in `onChange`.
 */
const ModelPicker = ({ value, onChange, disabled = false }) => {
  const [open, setOpen] = useState(false);
  const [showMore, setShowMore] = useState(false);
  const rootRef = useRef(null);
  const triggerRef = useRef(null);
  const menuRef = useRef(null);
  const [pos, setPos] = useState(null);
  const [models, setModels] = useState(AI_MODELS); // bundled list first, replaced by the API's when it answers

  const selected = models.find((m) => m.id === value) || models[0];
  const mainModels = models.filter((m) => m.group === 'main');
  const moreModels = models.filter((m) => m.group === 'more');

  // Each time the menu opens, ask the API which models recently hit their limit (best effort).
  useEffect(() => {
    if (!open) return undefined;
    let cancelled = false;
    fetchModelCatalog().then((list) => {
      if (cancelled || !list) return;
      setModels(list.map((m) => ({ ...m, isDefault: m.default })));
    });
    return () => { cancelled = true; };
  }, [open]);

  // The menu is rendered in a portal (fixed position) so no parent's overflow or z-index can clip it.
  const MENU_ESTIMATED_HEIGHT = 330;
  const updatePosition = () => {
    const rect = triggerRef.current?.getBoundingClientRect();
    if (!rect) return;
    const spaceBelow = window.innerHeight - rect.bottom;
    const openUp = spaceBelow < MENU_ESTIMATED_HEIGHT && rect.top > spaceBelow;
    const left = Math.max(8, Math.min(rect.left, window.innerWidth - 280));
    setPos(openUp ? { left, bottom: window.innerHeight - rect.top + 8 } : { left, top: rect.bottom + 8 });
  };

  useLayoutEffect(() => {
    if (!open) return undefined;
    updatePosition();
    window.addEventListener('resize', updatePosition);
    window.addEventListener('scroll', updatePosition, true);
    return () => {
      window.removeEventListener('resize', updatePosition);
      window.removeEventListener('scroll', updatePosition, true);
    };
  }, [open]);

  useEffect(() => {
    if (!open) return undefined;
    const onPointerDown = (e) => {
      const inside = rootRef.current?.contains(e.target) || menuRef.current?.contains(e.target);
      if (!inside) setOpen(false);
    };
    const onKeyDown = (e) => {
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [open]);

  const choose = (id) => {
    onChange(id);
    setOpen(false);
    setShowMore(false);
  };

  const renderItem = (model) => {
    const limited = model.available === false && model.id !== selected.id;
    return (
    <button
      key={model.id}
      type="button"
      role="menuitemradio"
      aria-checked={model.id === selected.id}
      className={`mp-item ${model.id === selected.id ? 'is-selected' : ''} ${limited ? 'is-limited' : ''}`}
      aria-disabled={limited || undefined}
      onClick={() => { if (!limited) choose(model.id); }}
    >
      <span className="mp-item-text">
        <span className="mp-item-label">
          {model.label}
          {model.isDefault && <span className="mp-badge">Default</span>}
        </span>
        <span className="mp-item-hint">{limited ? 'At its free limit right now' : model.hint}</span>
      </span>
      {model.id === selected.id && <Check size={16} aria-hidden="true" />}
    </button>
    );
  };

  return (
    <div className="mp-root" ref={rootRef}>
      <button
        ref={triggerRef}
        type="button"
        className="mp-trigger"
        aria-haspopup="menu"
        aria-expanded={open}
        disabled={disabled}
        onClick={() => {
          setOpen((o) => !o);
          setShowMore(false);
        }}
      >
        <Sparkles size={14} aria-hidden="true" />
        <span className="mp-trigger-label">{selected.label}</span>
        <ChevronDown size={14} aria-hidden="true" className={open ? 'mp-chevron is-open' : 'mp-chevron'} />
      </button>

      {open && pos && createPortal(
        <div className="mp-menu" role="menu" aria-label="Choose AI model" ref={menuRef} style={pos}>
          {mainModels.map(renderItem)}

          {moreModels.length > 0 && (
            <div className="mp-more-wrap">
              <button
                type="button"
                className={`mp-item mp-more ${showMore ? 'is-open' : ''}`}
                aria-haspopup="menu"
                aria-expanded={showMore}
                onClick={() => setShowMore(true)}
                onMouseEnter={() => setShowMore(true)}
              >
                <span className="mp-item-label">More models</span>
                <ChevronRight size={16} aria-hidden="true" />
              </button>

              {showMore && (
                <div className="mp-submenu" role="menu" aria-label="More AI models">
                  {moreModels.map(renderItem)}
                </div>
              )}
            </div>
          )}
        </div>,
        document.body
      )}
    </div>
  );
};

export default ModelPicker;
