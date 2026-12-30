import { useState, useMemo } from 'react'
import {
  summary as fullSummary,
  rootCauses as fullRootCauses,
  trueFill as fullTrueFill,
  exposure as fullExposure,
  auditRows,
  portfolioShipments,
  chargebackRows,
} from './data'
import {
  WINDOW_PRESETS,
  DEFAULT_PRESET_KEY,
  presetToRange,
  filterByShipDate,
  filterChargebacks,
  computeSummary,
  computeRootCauses,
  computeTrueFill,
  computeExposure,
  retailerUnitFill,
  finesByCause,
} from './computeMetrics'
import type { Summary, Exposure } from './types'
import { ChapterNav } from './components/ChapterNav'
import { ReconciliationView } from './chapters/ReconciliationView/ReconciliationView'
import { AuditSheetView } from './chapters/AuditSheetView/AuditSheetView'
import { formatPercent, formatPts } from './utils/format'
import './App.css'

const CORPUS_START = fullSummary.window_start
const CORPUS_END = fullSummary.window_end

function HeadlineHook({ summary, exposure }: { summary: Summary; exposure: Exposure }) {
  return (
    <section className="headline-hook" aria-labelledby="headline-title">
      <div className="headline-hook__inner">
        <div className="headline-hook__numbers">
          <div className="headline-hook__number-block">
            <span className="headline-hook__pct">{formatPercent(summary.internal_fill_rate)}</span>
            <span className="headline-hook__label">
              Cinderhaven internal fill rate<br />
              <span className="headline-hook__sublabel">
                all retailers, measured at the shipping dock
                {summary.retailer_unit_fill !== undefined && summary.retailer_unit_fill > 0
                  ? ` (${(summary.retailer_unit_fill * 100).toFixed(1)} percent of units to the national mass retailer alone)`
                  : ''}
              </span>
            </span>
          </div>

          <div className="headline-hook__divider" aria-hidden="true">≠</div>

          <div className="headline-hook__number-block">
            <span className="headline-hook__pct headline-hook__pct--low">{formatPercent(summary.retailer_otif)}</span>
            <span className="headline-hook__label">
              National mass retailer shipments on time and complete<br />
              <span className="headline-hook__sublabel">measured at their receiving dock</span>
            </span>
          </div>
        </div>

        <p className="headline-hook__gap ll-measure-narrow" id="headline-title">
          {formatPts(summary.gap_pts)} gap. Different docks. Different questions. Different baselines.
        </p>
        <p className="headline-hook__gap headline-hook__gap--exposure ll-measure-narrow">
          ${Math.round(exposure.annual_fines / 1000)}K a year in measured fines. A further $
          {Math.round(exposure.annual_velocity_damage / 1000)}K is a modeled estimate of lost
          sales at an assumed $3.50 a unit, not a measurement · {summary.window_start} to {summary.window_end}
        </p>
      </div>
    </section>
  )
}

function WindowPresetBar({ activeKey, onChange }: { activeKey: string; onChange: (key: string) => void }) {
  return (
    <div className="window-preset-bar" role="group" aria-label="Date range">
      {WINDOW_PRESETS.map((p) => (
        <button
          key={p.key}
          className={`window-preset-btn${activeKey === p.key ? ' window-preset-btn--active' : ''}`}
          onClick={() => onChange(p.key)}
          aria-pressed={activeKey === p.key}
        >
          {p.label}
        </button>
      ))}
    </div>
  )
}

function App() {
  const [chapter, setChapter] = useState<1 | 2>(1)
  const [presetKey, setPresetKey] = useState(DEFAULT_PRESET_KEY)

  const computed = useMemo(() => {
    const preset = WINDOW_PRESETS.find((p) => p.key === presetKey)!
    const range = presetToRange(preset, CORPUS_START, CORPUS_END)

    if (preset.key === 'all') {
      return {
        summary: { ...fullSummary, retailer_unit_fill: retailerUnitFill(auditRows) },
        rootCauses: fullRootCauses,
        trueFill: fullTrueFill,
        exposure: { ...fullExposure, fines_by_cause: finesByCause(chargebackRows, range) },
        filteredAudit: auditRows,
      }
    }

    const filteredPortfolio = filterByShipDate(portfolioShipments, range)
    const filteredAudit = filterByShipDate(auditRows, range)
    const filteredChargebacks = filterChargebacks(chargebackRows, range)

    const summary = computeSummary(filteredAudit, filteredPortfolio, range)
    const rootCauses = computeRootCauses(filteredAudit, summary)
    const trueFill = computeTrueFill(filteredAudit)
    const exposure = computeExposure(filteredAudit, filteredChargebacks, range)

    return { summary, rootCauses, trueFill, exposure, filteredAudit }
  }, [presetKey])

  return (
    <div className="app-shell lailara-page">
      <header className="lailara-header">
        <nav className="lailara-nav-inner">
          <a href="https://lailarallc.com" className="lailara-wordmark" target="_blank" rel="noopener">
            Lailara LLC
          </a>
          <span className="lailara-tool-name">OTIF Blind Spot</span>
        </nav>
      </header>

      <header className="app-header">
        <span className="brand-name">OTIF Blind Spot</span>
        <span className="brand-subtitle">Cinderhaven</span>
      </header>

      <HeadlineHook summary={computed.summary} exposure={computed.exposure} />

      <WindowPresetBar activeKey={presetKey} onChange={setPresetKey} />

      <ChapterNav activeChapter={chapter} onChapterChange={setChapter} />

      <main className="app-main lailara-main">
        {chapter === 1 && (
          <ReconciliationView
            summary={computed.summary}
            rootCauses={computed.rootCauses}
            trueFill={computed.trueFill}
            exposure={computed.exposure}
            exposureScope={presetKey === 'all'
              ? 'Annualized from full observation period (Jan 2023 - Dec 2025).'
              : `Annualized from last ${WINDOW_PRESETS.find(p => p.key === presetKey)!.weeks} weeks.`}
          />
        )}
        {chapter === 2 && (
          <AuditSheetView rows={computed.filteredAudit} />
        )}
      </main>

      <footer className="lailara-footer">
        <div className="lailara-footer-inner">
          <p>Built by <a href="https://lailarallc.com" target="_blank" rel="noopener">Lailara LLC</a>: data operations, data and process hygiene, and business intelligence. <a href="https://lailarallc.com/contact" target="_blank" rel="noopener">Write to me</a>. <a href="https://lailarallc.com/work" target="_blank" rel="noopener">See more examples</a>.</p>
          <p className="lailara-footer-note">Data: Cinderhaven Provisions synthetic dataset.</p>
        </div>
      </footer>
    </div>
  )
}

export default App
