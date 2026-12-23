import React from 'react';
import LegalPage from './LegalPage';

const sections = [
  {
    title: 'What we collect',
    body: [
      ['Account: your name, email address and a bcrypt hash of your password (we never store the password itself).',
        'Your roadmaps: the plans the AI generates for you, your progress, and names you give them.',
        'The text you type into the prompt box when you generate a roadmap, including skills and education you add in the "tell us more" dialog.'],
      'Guests who generate a preview roadmap are not stored on our servers. The preview lives in your browser until you sign up and save it.',
    ],
  },
  {
    title: 'How the AI uses your text',
    body: [
      'To build a roadmap, your prompt is sent to Google\'s Gemini API. Google processes it under its own terms. Do not put secrets or sensitive personal data in a prompt.',
    ],
  },
  {
    title: 'Where your data lives',
    body: [
      ['The website is hosted on Vercel.', 'The API runs on Render.', 'The database is TiDB Cloud (connections are encrypted).', 'AI requests go to Google Gemini.'],
      'The page also loads the Inter font from Google Fonts, which means your browser contacts Google when the page opens.',
    ],
  },
  {
    title: 'Cookies and local storage',
    body: [
      'We do not use advertising or analytics cookies. We store a few items in your browser\'s local storage so the app works: your sign-in token, your chosen AI model, an unsent prompt draft, and a guest preview roadmap.',
    ],
  },
  {
    title: 'Your choices',
    body: [
      ['Edit your name and email, or change your password, in your profile.',
        'Delete your account in your profile: this permanently removes your account, roadmaps and progress.',
        'Clear your browser\'s site data to remove everything stored locally.'],
      'Roadmaps the AI marks as not feasible are removed automatically after 72 hours.',
    ],
  },
  {
    title: 'Sharing',
    body: ['We do not sell your data and we do not share it with anyone except the services listed above that make the app run.'],
  },
  {
    title: 'Contact',
    body: ['Questions or requests: open an issue at github.com/keshav-dhanka/CareerWeave/issues.'],
  },
];

const Privacy = () => (
  <LegalPage
    title="Privacy Policy"
    updated="23 December 2026"
    intro="CareerWeave is an early-stage project. This page explains in plain language what we collect and why."
    sections={sections}
  />
);

export default Privacy;
