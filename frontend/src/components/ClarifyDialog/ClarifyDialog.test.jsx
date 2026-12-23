import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ClarifyDialog from './ClarifyDialog';

const baseInfo = {
  missing: ['skills', 'education'],
  target_role: 'Content Creator',
  suggested_skills: ['Canva', 'SEO'],
};

const setup = (info = baseInfo) => {
  const onSubmit = vi.fn();
  const onCancel = vi.fn();
  render(<ClarifyDialog info={info} onSubmit={onSubmit} onCancel={onCancel} />);
  return { onSubmit, onCancel, user: userEvent.setup() };
};

const generate = () => screen.getByRole('button', { name: /generate my roadmap/i });

describe('ClarifyDialog', () => {
  it('shows only the sections the server says are missing', () => {
    setup();
    expect(screen.getByText(/which of these do you already know/i)).toBeInTheDocument();
    expect(screen.getByText(/your education/i)).toBeInTheDocument();
    expect(screen.queryByText(/what role do you want/i)).not.toBeInTheDocument();
  });

  it('keeps Generate disabled until the skills question is answered or skipped', async () => {
    const { user } = setup();
    expect(generate()).toBeDisabled();
    await user.click(screen.getByRole('button', { name: 'Canva' }));
    expect(generate()).toBeEnabled();
    await user.click(screen.getByRole('button', { name: 'Canva' }));
    expect(generate()).toBeDisabled();
    await user.click(screen.getAllByRole('button', { name: 'Skip' })[0]);
    expect(generate()).toBeEnabled();
  });

  it('"I\'m just starting out" and picked skills are mutually exclusive', async () => {
    const { user } = setup();
    const beginner = screen.getByRole('button', { name: /just starting out/i });
    await user.click(screen.getByRole('button', { name: 'SEO' }));
    await user.click(beginner);
    expect(screen.getByRole('button', { name: 'SEO' })).toHaveAttribute('aria-pressed', 'false');
    expect(beginner).toHaveAttribute('aria-pressed', 'true');
    await user.click(screen.getByRole('button', { name: 'SEO' }));
    expect(beginner).toHaveAttribute('aria-pressed', 'false');
  });

  it('adds a custom skill with Enter and ignores case-insensitive duplicates', async () => {
    const { user, onSubmit } = setup();
    const input = screen.getByPlaceholderText(/add your own skill/i);
    await user.type(input, 'Excel{Enter}');
    await user.type(input, 'excel{Enter}');
    await user.type(input, 'canva{Enter}');
    expect(screen.getAllByRole('button', { name: 'Excel' })).toHaveLength(1);
    await user.click(generate());
    expect(onSubmit).toHaveBeenCalledWith({ skills: ['Excel', 'Canva'] });
  });

  it('de-duplicates repeated suggestions from the server', () => {
    setup({ ...baseInfo, suggested_skills: ['Canva', 'canva', 'Canva'] });
    expect(screen.getAllByRole('button', { name: /^canva$/i })).toHaveLength(1);
  });

  it('submits education, and leaves it out when skipped', async () => {
    const first = setup();
    await first.user.click(screen.getByRole('button', { name: 'SEO' }));
    await first.user.click(screen.getByRole('button', { name: 'Diploma' }));
    await first.user.click(generate());
    expect(first.onSubmit).toHaveBeenCalledWith({ skills: ['SEO'], education: 'Diploma' });
  });

  it('skipping education sends no education', async () => {
    const { user, onSubmit } = setup();
    await user.click(screen.getByRole('button', { name: 'SEO' }));
    await user.click(screen.getByRole('button', { name: 'Diploma' }));
    await user.click(screen.getAllByRole('button', { name: 'Skip' })[1]);
    await user.click(generate());
    expect(onSubmit).toHaveBeenCalledWith({ skills: ['SEO'] });
  });

  it('asks for a role (2+ characters) when the prompt had none, and sends it', async () => {
    const { user, onSubmit } = setup({ missing: ['role', 'skills'], target_role: null, suggested_skills: ['SQL'] });
    await user.click(screen.getByRole('button', { name: /just starting out/i }));
    expect(generate()).toBeDisabled();
    const role = screen.getByPlaceholderText(/content creator, data analyst/i);
    await user.type(role, 'A');
    expect(generate()).toBeDisabled();
    await user.type(role, 'nalyst');
    expect(generate()).toBeEnabled();
    await user.click(generate());
    expect(onSubmit).toHaveBeenCalledWith({ skills: [], target_role: 'Analyst' });
  });

  it('closes with Escape, Cancel and the X button without submitting', async () => {
    const { user, onCancel, onSubmit } = setup();
    await user.keyboard('{Escape}');
    await user.click(screen.getByRole('button', { name: 'Cancel' }));
    await user.click(screen.getByRole('button', { name: 'Close' }));
    expect(onCancel).toHaveBeenCalledTimes(3);
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it('keeps Tab inside the dialog and returns focus to the opener on close', async () => {
    const opener = document.createElement('button');
    document.body.appendChild(opener);
    opener.focus();
    const user = userEvent.setup();
    const { unmount } = render(<ClarifyDialog info={baseInfo} onSubmit={vi.fn()} onCancel={vi.fn()} />);

    const dialog = screen.getByRole('dialog');
    expect(dialog).toContainElement(document.activeElement); // focus moved in

    for (let i = 0; i < 40; i += 1) {
      await user.tab();
      expect(dialog).toContainElement(document.activeElement); // never escapes to the page behind
    }
    await user.tab({ shift: true });
    expect(dialog).toContainElement(document.activeElement);

    unmount();
    expect(opener).toHaveFocus();
    opener.remove();
  });
});
