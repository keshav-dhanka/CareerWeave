import React, { useState, useEffect, useRef, useLayoutEffect, useMemo } from 'react';
import { motion, AnimatePresence, useMotionValue } from 'framer-motion';
import { Check, Clock, Lock } from 'lucide-react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { brainPathsData } from '../data/brainPaths';
import './Steps.css';

gsap.registerPlugin(ScrollTrigger);

const stepsData = [
  {
    num: "01",
    title: "Tell Us Your Goal",
    desc: "Describe your dream role and current skills in simple words. No resume upload required—just talk to us."
  },
  {
    num: "02",
    title: "We Analyze Your Path",
    desc: "CareerWeave performs a \"Delta Analysis,\" auditing your current skills against real-world industry demands to find exactly what's missing."
  },
  {
    num: "03",
    title: "Get Your Personalized Roadmap",
    desc: "Receive a structured, week-by-week project-based roadmap. Every week has a clear milestone, curated resources, and a path to progress."
  }
];

const keywordsS1 = [
  { term: "B.Tech", label: "Education" },
  { term: "Python", label: "Skill" },
  { term: "Data Scientist", label: "Goal" }
];

const State1Input = () => {
  const [text, setText] = useState('');
  const [typingFinished, setTypingFinished] = useState(false);
  const [showTags, setShowTags] = useState(false);
  const fullText = "I'm a B.Tech student. I know Python. I want to be a Data Scientist.";

  useEffect(() => {
    let i = 0;
    let tagTimeout;
    const intervalId = setInterval(() => {
      setText(fullText.slice(0, i + 1));
      i++;
      if (i === fullText.length) {
        clearInterval(intervalId);
        setTypingFinished(true);
        tagTimeout = setTimeout(() => setShowTags(true), 400);
      }
    }, 45);
    return () => {
      clearInterval(intervalId);
      if (tagTimeout) clearTimeout(tagTimeout);
    };
  }, []);

  const renderText = () => {
    if (!typingFinished) return text;

    const escapedKeywords = keywordsS1.map(k => k.term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
    const pattern = new RegExp(`(${escapedKeywords.join('|')})`, 'g');
    const parts = fullText.split(pattern);

    return parts.map((part, idx) => {
      const isKeyword = keywordsS1.some(k => k.term === part);
      return (
        <span key={idx} className={isKeyword && showTags ? "highlight-keyword" : ""}>
          {part}
        </span>
      );
    });
  };

  return (
    <div className="state-visual-container s1-semantic">
      {/* Micro Badges Top */}
      <div className="micro-badges-row">
        <div className="micro-badge pulse-breath">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" aria-hidden="true"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z" /></svg>
          <span>Instant Access</span>
        </div>
        <div className="micro-badge pulse-breath">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" aria-hidden="true"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><polyline points="22 4 12 14.01 9 11.01" /></svg>
          <span>Industry-Backed</span>
        </div>
        <div className="micro-badge pulse-breath">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" aria-hidden="true"><path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z" /><line x1="7" y1="7" x2="7.01" y2="7" /></svg>
          <span>100% Free</span>
        </div>
      </div>

      <div className="input-box-wrapper semantic-box">
        <div className="sleek-input">
          {renderText()}
          {!typingFinished && (
            <motion.span
              className="typing-cursor"
              animate={{ opacity: [1, 0] }}
              transition={{ repeat: Infinity, duration: 0.8 }}
            />
          )}
        </div>

        {/* Falling Pills / Tags */}
        <div className="detected-tags-container">
          <AnimatePresence>
            {showTags && keywordsS1.map((tag) => (
              <motion.div
                key={tag.term}
                className="semantic-pill"
                initial={{ opacity: 0, y: 15, scale: 0.9 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                transition={{ type: "spring", stiffness: 200, damping: 20 }}
              >
                <span className="pill-label">{tag.label}:</span>
                <span className="pill-term">{tag.term}</span>
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
};

const logMessagesS2 = [
  { type: 'log', text: "[LOG]: SYNCING SKILLSET_04" },
  { type: 'analysis', text: "[ANALYSIS]: FOUND 85% MATCH" },
  { type: 'alert', text: "[ALERT]: CRITICAL GAP IN 'ADVANCED ML'" }
];

const badgesS2 = [
  { id: 1, label: 'Python', top: '25%', delay: 0 },
  { id: 2, label: 'SQL', top: '50%', delay: 0.8 },
  { id: 3, label: 'ML', top: '75%', delay: 1.6 }
];




const CareerWeaveBrain = () => {
  const pathVariants = {
    hidden: { pathLength: 0, opacity: 0 },
    visible: (i) => ({
      pathLength: 1,
      opacity: 1,
      transition: {
        pathLength: { delay: i * 0.005, duration: 1.2, ease: "easeInOut" },
        opacity: { delay: i * 0.005, duration: 0.4 }
      }
    })
  };

  const getColor = (originalColor, isFill) => {
    if (!originalColor) return isFill ? 'none' : 'transparent';
    const color = originalColor.toUpperCase();
    if (color === '#DC143C') return 'var(--accent-orange)';
    if (color === '#F08080') return 'var(--accent-orange)';
    if (color === '#4169E1') return 'var(--accent-color)';
    if (color === '#00BFFF') return 'var(--accent-cyan)';
    if (color === '#BA55D3') return 'var(--accent-color)';
    if (color === '#00CED1') return 'var(--accent-cyan)';
    if (color === '#FFD700') return 'var(--accent-orange)';
    if (color === '#FF0000') return 'var(--accent-orange)';
    return originalColor;
  };

  return (
    <svg 
      viewBox="0 0 1070 973" 
      className="cw-special-brain-svg" 
      style={{ width: '100%', height: '100%', overflow: 'visible' }}
    >
      <defs>
        <filter id="brainGlow" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="3" result="blur" />
          <feComposite in="SourceGraphic" in2="blur" operator="over" />
        </filter>
      </defs>
      <g filter="url(#brainGlow)">
        {brainPathsData.map((path, i) => (
          <motion.path
            key={i}
            d={path.d}
            stroke={getColor(path.stroke, false)}
            strokeWidth={path.strokeWidth || (path.stroke ? 0.75 : 0)}
            strokeLinecap={path.strokeLinecap}
            strokeLinejoin={path.strokeLinejoin}
            fill={getColor(path.fill, true)}
            fillOpacity={path.fill ? 0.4 : 0}
            variants={pathVariants}
            initial="hidden"
            animate="visible"
            custom={i}
          />
        ))}
      </g>
    </svg>
  );
};

const State2Analysis = () => {
  const [logs, setLogs] = useState([]);

  useEffect(() => {
    setLogs([]);
    const timers = logMessagesS2.map((msg, i) =>
      setTimeout(() => {
        setLogs(prev => [...prev, msg]);
      }, 1000 + i * 1800)
    );
    return () => timers.forEach(clearTimeout);
  }, []);

  return (
    <div className="state-visual-container s2-neural">
      {/* Global Heartbeat Atmosphere with Sharp Lub-Dub Rhythm */}
      <div className="heartbeat-atmosphere">
        <motion.div
          className="atm-pulse lub"
          animate={{ 
            scale: [1, 2.5, 1], 
            opacity: [0, 0.6, 0] 
          }}
          transition={{ 
            duration: 3, 
            repeat: Infinity, 
            times: [0, 0.05, 0.15],
            ease: "easeOut" 
          }}
        />
        <motion.div
          className="atm-pulse dub"
          animate={{ 
            scale: [1, 2, 1], 
            opacity: [0, 0.4, 0] 
          }}
          transition={{ 
            duration: 3, 
            repeat: Infinity, 
            times: [0, 0.05, 0.15],
            delay: 0.25,
            ease: "easeOut" 
          }}
        />
      </div>

      <motion.div 
        className="s2-content-pulse-wrapper"
        animate={{ scale: [1, 1.015, 1, 1.01, 1] }}
        transition={{ 
          duration: 3, 
          repeat: Infinity, 
          times: [0, 0.05, 0.1, 0.3, 0.4] 
        }}
        style={{ width: '100%', height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '1.5em' }}
      >
        <div className="neural-lume-core">
          <div className="brain-container">
          <CareerWeaveBrain />
        </div>

        {/* Floating Badges with DoF and Vanishing */}
        {badgesS2.map(badge => (
          <motion.div
            key={badge.id}
            className="neural-badge"
            style={{ top: badge.top }}
            initial={{ x: -200, opacity: 0, filter: 'blur(8px)' }}
            animate={{
              x: [-200, 0],
              opacity: [0, 1, 1, 0],
              filter: ['blur(8px)', 'blur(0px)', 'blur(0px)', 'blur(4px)'],
              scale: [0.8, 1.1, 1, 0.4]
            }}
            transition={{
              duration: 3.5,
              repeat: Infinity,
              delay: badge.delay,
              times: [0, 0.4, 0.85, 1],
              ease: "linear"
            }}
          >
            {badge.label}
          </motion.div>
        ))}
      </div>

      {/* Terminal Style Status Log */}
      <div className="terminal-log">
        <div className="terminal-header">
          <div className="t-dot t-red" />
          <div className="t-dot t-yellow" />
          <div className="t-dot t-green" />
          <span>SYSTEM_ANALYSIS</span>
        </div>
        <div className="terminal-body">
          <AnimatePresence mode="wait">
            {logs.slice(-1).map((log) => (
              <motion.div
                key={log.text}
                initial={{ opacity: 0, y: 15 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -15 }}
                className={`log-line ${log.type} glitch-text`}
                data-text={log.text}
              >
                {log.text}
              </motion.div>
            ))}
          </AnimatePresence>
          <div className="terminal-cursor" />
        </div>
      </div>
    </motion.div>
  </div>
);
};

// Helper Components for Glow-Threads
const useBezierPath = (sx, sy, tx, ty) => {
  const [path, setPath] = useState('');
  useEffect(() => {
    // Offset by roughly half the node width (62.5) and height (30) to anchor at center
    const update = () => {
      const x1 = sx.get() + 62.5;
      const y1 = sy.get() + 30;
      const x2 = tx.get() + 62.5;
      const y2 = ty.get() + 30;
      setPath(`M ${x1} ${y1} C ${(x1+x2)/2} ${y1}, ${(x1+x2)/2} ${y2}, ${x2} ${y2}`);
    };
    update();
    const us1 = sx.on("change", update);
    const uy1 = sy.on("change", update);
    const us2 = tx.on("change", update);
    const uy2 = ty.on("change", update);
    return () => { us1(); uy1(); us2(); uy2(); };
  }, [sx, sy, tx, ty]);
  return path;
};

const ThreadPath = ({ sx, sy, tx, ty, className }) => {
  const path = useBezierPath(sx, sy, tx, ty);
  return <path d={path} className={className} />;
};

const ThreadPulse = ({ sx, sy, tx, ty }) => {
  const path = useBezierPath(sx, sy, tx, ty);
  return (
    <motion.path
      d={path}
      pathLength="1"
      stroke="url(#pulseGrad)"
      strokeWidth="3"
      fill="none"
      strokeDasharray="0.15 0.85"
      animate={{ strokeDashoffset: [1, 0] }}
      transition={{ duration: 1.5, repeat: Infinity, ease: "linear" }}
      className="thread-pulse"
    />
  );
};

const State3Outcome = () => {
  const containerRef = useRef(null);

  // Motion values to track each node's position for the dynamic SVG threads
  const n1x = useMotionValue(10); const n1y = useMotionValue(20);
  const n2x = useMotionValue(130); const n2y = useMotionValue(120);
  const n3x = useMotionValue(250); const n3y = useMotionValue(20);
  const n4x = useMotionValue(370); const n4y = useMotionValue(120);

  const nodes = [
    { id: 'n1', label: 'Week 1', title: 'Python Core', status: 'completed', x: n1x, y: n1y, icon: <Check size={14}/> },
    { id: 'n2', label: 'Week 2', title: 'SQL & Data', status: 'progress', x: n2x, y: n2y, icon: <Clock size={14}/> },
    { id: 'n3', label: 'Week 3', title: 'ML Models', status: 'locked', x: n3x, y: n3y, icon: <Lock size={14}/> },
    { id: 'n4', label: 'Week 4', title: 'Predictor', status: 'locked', x: n4x, y: n4y, icon: <Lock size={14}/> },
  ];

  return (
    <div className="state-visual-container s3-outcome" ref={containerRef}>
      {/* SVG Canvas for Threads */}
      <svg className="glow-threads-svg">
        <defs>
          <linearGradient id="pulseGrad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="var(--accent-orange)" stopOpacity="0"/>
            <stop offset="50%" stopColor="var(--accent-orange)" stopOpacity="1"/>
            <stop offset="100%" stopColor="var(--accent-orange)" stopOpacity="0"/>
          </linearGradient>
        </defs>
        
        {/* Static Background Threads */}
        <ThreadPath sx={n1x} sy={n1y} tx={n2x} ty={n2y} className="thread completed" />
        <ThreadPath sx={n2x} sy={n2y} tx={n3x} ty={n3y} className="thread locked" />
        <ThreadPath sx={n3x} sy={n3y} tx={n4x} ty={n4y} className="thread locked" />
        
        {/* Glowing Pulse Thread (W1 to W2) */}
        <ThreadPulse sx={n1x} sy={n1y} tx={n2x} ty={n2y} />
      </svg>

      {/* Draggable Glass Nodes */}
      {nodes.map(node => (
        <motion.div
          key={node.id}
          className={`weave-node ${node.status}`}
          style={{ x: node.x, y: node.y }}
          drag
          dragConstraints={containerRef}
          dragElastic={0.2}
          dragTransition={{ bounceStiffness: 600, bounceDamping: 20 }}
          whileHover={{ scale: 1.05 }}
          whileDrag={{ scale: 1.1, zIndex: 10, cursor: 'grabbing' }}
        >
          <div className="node-header">
            <span className="node-week">{node.label}</span>
            <div className="node-icon">{node.icon}</div>
          </div>
          <h4 className="node-title">{node.title}</h4>
          {node.status === 'progress' && <div className="pulse-dot" />}
        </motion.div>
      ))}
    </div>
  );
};

const BackgroundNodes = () => {
  const { dots, lines } = useMemo(() => {
    const rows = 20;
    const cols = 25;
    const d = [];
    const l = [];

    // Generate grid dots with jitter
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        d.push({
          id: r * cols + c,
          x: (c / (cols - 1)) * 100 + (Math.random() - 0.5) * 2,
          y: (r / (rows - 1)) * 100 + (Math.random() - 0.5) * 2,
          size: Math.random() * 2 + 1.5,
          r,
          c
        });
      }
    }

    // Connect dots to neighbors
    for (let i = 0; i < d.length; i++) {
      const p = d[i];
      // Right neighbor
      if (p.c < cols - 1) {
        const right = d[i + 1];
        l.push({ x1: p.x, y1: p.y, x2: right.x, y2: right.y });
      }
      // Bottom neighbor
      if (p.r < rows - 1) {
        const bottom = d[i + cols];
        l.push({ x1: p.x, y1: p.y, x2: bottom.x, y2: bottom.y });
      }
      // Diagonal neighbor (optional for more abstract look)
      if (p.c < cols - 1 && p.r < rows - 1 && Math.random() > 0.7) {
        const diag = d[i + cols + 1];
        l.push({ x1: p.x, y1: p.y, x2: diag.x, y2: diag.y });
      }
    }
    return { dots: d, lines: l };
  }, []);

  return (
    <div className="steps-bg-nodes">
      <svg className="nodes-lines-svg" viewBox="0 0 100 100" preserveAspectRatio="none">
        {lines.map((line, i) => (
          <line
            key={i}
            x1={`${line.x1}%`}
            y1={`${line.y1}%`}
            x2={`${line.x2}%`}
            y2={`${line.y2}%`}
            className="mesh-line"
          />
        ))}
      </svg>

      {/* Static Gray Dots */}
      <div className="dots-layer gray-dots">
        {dots.map(dot => (
          <div
            key={dot.id}
            className="node-dot-static"
            style={{
              left: `${dot.x}%`,
              top: `${dot.y}%`,
              width: `${dot.size}px`,
              height: `${dot.size}px`
            }}
          />
        ))}
      </div>

      {/* Glowing Dots (Revealed by Mask) */}
      <div className="dots-layer glowing-dots">
        {dots.map(dot => (
          <div
            key={dot.id}
            className="node-dot-glow"
            style={{
              left: `${dot.x}%`,
              top: `${dot.y}%`,
              width: `${dot.size}px`,
              height: `${dot.size}px`
            }}
          />
        ))}
      </div>
    </div>
  );
};

const Steps = () => {
  const [activeStep, setActiveStep] = useState(0);
  const mainRef = useRef(null);
  const pinRef = useRef(null);

  useLayoutEffect(() => {
    let ctx = gsap.context(() => {
      ScrollTrigger.create({
        trigger: pinRef.current,
        start: "top 10%",
        end: "+=1500",
        pin: true,
        onUpdate: (self) => {
          const step = Math.min(2, Math.floor(self.progress * 3));
          setActiveStep(step);
        }
      });
    }, pinRef);
    return () => ctx.revert();
  }, []);

  const getYPos = (step) => {
    if (step === 0) return 73;
    if (step === 1) return 220;
    return 367;
  };

  return (
    <div className="steps-grand-wrapper">
      <section
        className="steps-section"
        id="how-it-works"
        ref={mainRef}
        onMouseMove={(e) => {
          if (!mainRef.current) return;
          const rect = mainRef.current.getBoundingClientRect();
          mainRef.current.style.setProperty('--mouse-x', `${e.clientX - rect.left}px`);
          mainRef.current.style.setProperty('--mouse-y', `${e.clientY - rect.top}px`);
        }}
      >
        <BackgroundNodes />
        <div className="container steps-main-container">
          <div className="steps-header">
            <h2 className="section-heading">
              <span>Transform {' '}</span>
              <span className="gradient-highlight">Your Career</span> in{' '}
              <span className="highlight-wrapper">
                <span>3 Simple Steps</span>
                <svg className="handdrawn-line" viewBox="0 0 200 20" preserveAspectRatio="none">
                  <path d="M 5,15 Q 50,5 100,12 T 195,10" stroke="var(--accent-orange)" strokeWidth="5" fill="none" strokeLinecap="round" />
                </svg>
              </span>
            </h2>
            <p className="section-subheading">
              No complex setups or endless forms. Just tell us your goal, and we’ll architect the rest.
            </p>
          </div>

          <div ref={pinRef} className="steps-pinned-section">
            <div className="steps-grid">
              {/* SVG Connection */}
              <svg className="connection-svg" viewBox="0 0 100 440" preserveAspectRatio="none">
                {/* Main curved connection line */}
                <motion.path
                  animate={{
                    d: `M 0,${getYPos(activeStep)} C 45,${getYPos(activeStep)} 45,220 92,220`,
                    stroke: activeStep === 0 ? '#f8fafc' : activeStep === 1 ? '#ff6b4a' : '#3b82f6'
                  }}
                  strokeWidth="3"
                  fill="none"
                  strokeLinecap="round"
                  vectorEffect="non-scaling-stroke"
                  transition={{ type: "spring", stiffness: 80, damping: 20 }}
                />
                {/* Cursor-style Arrowhead */}
                <motion.path
                  d="M 88,210 L 105,220 L 88,230 L 93,220 Z"
                  animate={{
                    stroke: activeStep === 0 ? '#f8fafc' : activeStep === 1 ? '#ff6b4a' : '#3b82f6',
                    fill: activeStep === 0 ? '#f8fafc' : activeStep === 1 ? '#ff6b4a' : '#3b82f6'
                  }}
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  vectorEffect="non-scaling-stroke"
                  transition={{ type: "spring", stiffness: 80, damping: 20 }}
                />
              </svg>

              <div className="steps-left">
                <div className="vertical-timeline-line"></div>
                {stepsData.map((step, index) => {
                  const isActive = activeStep === index;
                  const isPast = index < activeStep;
                  return (
                    <div
                      key={`${index}-${isActive}`}
                      className={`fluid-step-card step-${index} ${isActive ? 'active' : ''} ${isPast ? 'past' : ''}`}
                      onMouseEnter={() => setActiveStep(index)}
                    >
                      <div className="step-node-wrapper">
                        <div className={`step-node ${isActive ? 'glow' : ''}`}></div>
                        <div className="step-number">{step.num}</div>
                      </div>
                      <div className="step-content">
                        <h3>{step.title}</h3>
                        <p>{step.desc}</p>
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="steps-right">
                <div className="master-visual-window glass-panel">
                  <AnimatePresence mode="wait">
                    {activeStep === 0 && (
                      <motion.div key="s1" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }} transition={{ duration: 0.3 }} className="state-wrapper">
                        <State1Input />
                      </motion.div>
                    )}
                    {activeStep === 1 && (
                      <motion.div key="s2" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }} transition={{ duration: 0.3 }} className="state-wrapper">
                        <State2Analysis />
                      </motion.div>
                    )}
                    {activeStep === 2 && (
                      <motion.div key="s3" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }} transition={{ duration: 0.3 }} className="state-wrapper">
                        <State3Outcome />
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              </div>
            </div>
          </div>
          <div className="mini-cta-bridge-steps">
            <p className="bridge-text">All you need to do is start. Your roadmap is one prompt away.</p>
            <a href="#hero" className="btn-get-started generate-btn" style={{ display: 'inline-block', textDecoration: 'none' }}>
              Generate Your Roadmap
            </a>
          </div>
        </div>
      </section>
    </div>
  );
};

export default Steps;
