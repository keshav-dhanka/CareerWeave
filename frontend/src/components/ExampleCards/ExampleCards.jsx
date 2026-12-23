import React from 'react';
import { useNavigate } from 'react-router-dom';
import { BarChart2, ChevronRight } from 'lucide-react';
import { EXAMPLE_ROADMAPS } from '../../data/examples';
import './ExampleCards.css';

import { ExampleCard, SkeletonCard } from '../../pages/ExampleRoadmaps/ExampleRoadmaps';

const TARGET_ROLES = [
  "Frontend Engineer",
  "UI/UX Designer",
  "Data Analyst",
  "Product Manager",
  "Automotive Tech",
  "Technical Writer"
];

const FEATURED_EXAMPLES = EXAMPLE_ROADMAPS
  .filter(ex => TARGET_ROLES.includes(ex.career_goal))
  .sort((a, b) => TARGET_ROLES.indexOf(a.career_goal) - TARGET_ROLES.indexOf(b.career_goal));

const ExampleCards = ({ loading: externalLoading }) => {
  const examples = FEATURED_EXAMPLES;
  const loading = false;
  const navigate = useNavigate();

  const isLoading = loading || externalLoading;

  return (
    <div className="bp-container">
      <div className="bp-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h2 className="bp-section-title">Example Roadmaps</h2>
        <button className="bp-view-all" onClick={() => navigate('/examples')}>
          View All
        </button>
      </div>
      {isLoading ? (
        <div className="examples-grid-dashboard">
          {[...Array(6)].map((_, i) => <SkeletonCard key={i} className="ec-skeleton-dashboard" />)}
        </div>
      ) : (
        <div className="examples-grid-dashboard">
          {examples.map(ex => (
            <ExampleCard key={ex.id} roadmap={ex} className="example-card-glass-dashboard" />
          ))}
        </div>
      )}
    </div>
  );
};

export default ExampleCards;
