import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { useDocumentTitle } from '../../hooks/useDocumentTitle';
import './LegalPage.css';

/** Shared layout for the Terms and Privacy pages. `sections` is [{ title, body: [paragraph | string[] list] }]. */
const LegalPage = ({ title, updated, intro, sections }) => {
  useDocumentTitle(title);

  return (
    <main className="legal-page">
      <div className="legal-card">
        <Link to="/" className="legal-back"><ArrowLeft size={16} aria-hidden="true" /> Back to CareerWeave</Link>
        <h1>{title}</h1>
        <p className="legal-updated">Last updated: {updated}</p>
        <p className="legal-intro">{intro}</p>

        {sections.map((section) => (
          <section key={section.title}>
            <h2>{section.title}</h2>
            {section.body.map((block, i) => (
              Array.isArray(block)
                ? <ul key={i}>{block.map((item) => <li key={item}>{item}</li>)}</ul>
                : <p key={i}>{block}</p>
            ))}
          </section>
        ))}
      </div>
    </main>
  );
};

export default LegalPage;
