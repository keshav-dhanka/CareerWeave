export const DOMAINS = [
  { name: 'All', color: '--accent-color' },
  { name: 'Tech', color: '--accent-cyan' },
  { name: 'Creative', color: '--accent-orange' },
  { name: 'Business', color: '--accent-green' },
  { name: 'Lifestyle', color: '--accent-color' },
  { name: 'Public Services', color: '--accent-cyan' },
  { name: 'Skilled Labor', color: '--accent-orange' }
];

export const getDomainColor = (domainName) => {
  const found = DOMAINS.find(d => d.name === domainName);
  return found ? found.color : '--accent-color';
};
