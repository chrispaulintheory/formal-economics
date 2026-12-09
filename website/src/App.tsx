import React, { useEffect, useState } from 'react';
import { LESSONS, LESSONS_BY_ID } from './data/curriculum';
import {
  ConceptMap,
  DepthLevel,
  GlossaryDialog,
} from './components/EpistemicUI';
import { NavArea, SiteFooter, SiteHeader } from './components/Shell';
import { checkM7Health, M7HealthStatus } from './utils/m7Api';
import { StartHerePage } from './pages/StartHerePage';
import { ExperimentPage } from './pages/ExperimentPage';
import { ProjectProgressPage } from './pages/ProjectProgressPage';
import { ResearchFrontierPage } from './pages/ResearchFrontierPage';
import { Lesson1, Lesson2, Lesson3 } from './lessons/Part1Lessons';
import { Lesson4, Lesson5, Lesson6 } from './lessons/Part2A';
import { Lesson7, Lesson8 } from './lessons/Part2B';
import { Lesson9, Lesson10 } from './lessons/Part3A';
import { Lesson11, Lesson12 } from './lessons/Part3B';
import { Lesson13 } from './lessons/Lesson13FormalGen';

const PARTS: Array<'PART I — THE PROBLEM' | 'PART II — HOW SCIENCE WORKS' | 'PART III — THE FORMAL ECONOMICS ENGINE'> = [
  'PART I — THE PROBLEM',
  'PART II — HOW SCIENCE WORKS',
  'PART III — THE FORMAL ECONOMICS ENGINE',
];

export default function App() {
  const [activeArea, setActiveArea] = useState<NavArea>('start');
  const [lessonId, setLessonId] = useState<number>(1);
  const [depth, setDepth] = useState<DepthLevel>('intuitive');
  const [showMap, setShowMap] = useState<boolean>(false);
  const [glossaryOpen, setGlossaryOpen] = useState<boolean>(false);
  const [glossaryTerm, setGlossaryTerm] = useState<string | null>(null);
  const [m7Health, setM7Health] = useState<M7HealthStatus>({ connected: false });

  useEffect(() => {
    checkM7Health().then(setM7Health);
  }, []);

  // Accessible SPA page title updates
  useEffect(() => {
    const areaTitles: Record<NavArea, string> = {
      start: 'Start Here',
      learn: `Lesson ${lessonId}: ${LESSONS_BY_ID[lessonId]?.shortTitle ?? ''}`,
      experiment: 'Experiment Sandbox',
      progress: 'Project Progress & Timeline',
      frontier: 'Research Frontier (M7–M10)',
    };
    document.title = `${areaTitles[activeArea]} | Formal Economics — The Economic Discovery Lab`;
  }, [activeArea, lessonId]);

  const openLesson = (id: number) => {
    setLessonId(id);
    setActiveArea('learn');
    setShowMap(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const navigateArea = (area: NavArea) => {
    setActiveArea(area);
    setShowMap(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const openGlossary = (termId?: string) => {
    setGlossaryTerm(termId ?? null);
    setGlossaryOpen(true);
  };

  const renderLesson = () => {
    const common = {
      depth,
      onSelectLesson: openLesson,
      onOpenGlossary: (id: string) => openGlossary(id),
      m7Health,
    };
    switch (lessonId) {
      case 1:
        return <Lesson1 {...common} />;
      case 2:
        return <Lesson2 {...common} />;
      case 3:
        return <Lesson3 {...common} />;
      case 4:
        return <Lesson4 {...common} />;
      case 5:
        return <Lesson5 {...common} />;
      case 6:
        return <Lesson6 {...common} />;
      case 7:
        return <Lesson7 {...common} />;
      case 8:
        return <Lesson8 {...common} />;
      case 9:
        return <Lesson9 {...common} />;
      case 10:
        return <Lesson10 {...common} />;
      case 11:
        return <Lesson11 {...common} />;
      case 12:
        return <Lesson12 {...common} />;
      case 13:
        return <Lesson13 {...common} />;
      default:
        return <Lesson1 {...common} />;
    }
  };

  return (
    <div>
      <SiteHeader
        activeArea={activeArea}
        onSelectArea={navigateArea}
        depth={depth}
        onChangeDepth={setDepth}
        showMap={showMap}
        onToggleMap={() => setShowMap((v) => !v)}
        onOpenGlossary={() => openGlossary()}
        m7Health={m7Health}
      />

      <main id="main-content" className="main-shell" tabIndex={-1}>
        {showMap && (
          <div style={{ marginBottom: '1.5rem' }}>
            <ConceptMap
              currentLessonId={activeArea === 'learn' ? lessonId : undefined}
              onSelectLesson={openLesson}
              onNavigateArea={(a) => navigateArea(a)}
            />
          </div>
        )}

        {activeArea === 'start' && (
          <StartHerePage onStartLesson={openLesson} onNavigate={navigateArea} />
        )}

        {activeArea === 'learn' && (
          <div className="lesson-shell">
            <aside className="lesson-sidebar" aria-label="Curriculum lessons">
              <div style={{ fontSize: '0.76rem', fontWeight: 700, color: 'var(--ink-primary)', paddingLeft: '0.45rem', marginBottom: '0.4rem' }}>
                GUIDED CURRICULUM (1–{LESSONS.length})
              </div>
              {PARTS.map((part) => (
                <div key={part}>
                  <div className="sidebar-part-label">{part.replace(' — ', ': ')}</div>
                  {LESSONS.filter((l) => l.part === part).map((l) => (
                    <button
                      key={l.id}
                      type="button"
                      className="sidebar-lesson-btn"
                      aria-current={lessonId === l.id ? 'step' : undefined}
                      onClick={() => openLesson(l.id)}
                    >
                      <span className="sidebar-lesson-num">{String(l.id).padStart(2, '0')}</span>
                      <span>
                        {l.shortTitle}
                        {l.flagship ? ' ★' : ''}
                      </span>
                    </button>
                  ))}
                </div>
              ))}
            </aside>
            <div>{renderLesson()}</div>
          </div>
        )}

        {activeArea === 'experiment' && <ExperimentPage onOpenLesson={openLesson} />}

        {activeArea === 'progress' && <ProjectProgressPage />}

        {activeArea === 'frontier' && <ResearchFrontierPage onOpenLesson={openLesson} />}
      </main>

      <SiteFooter />

      <GlossaryDialog
        open={glossaryOpen}
        activeTermId={glossaryTerm}
        onClose={() => setGlossaryOpen(false)}
        onJumpLesson={openLesson}
      />
    </div>
  );
}
