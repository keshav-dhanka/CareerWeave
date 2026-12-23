import exampleRoadmaps from './exampleRoadmaps.json';

// Example roadmaps are bundled with the frontend (no backend or database call needed).
export const EXAMPLE_ROADMAPS = exampleRoadmaps;

export const getExampleRoadmap = (id) =>
  EXAMPLE_ROADMAPS.find((roadmap) => String(roadmap.id) === String(id)) || null;
