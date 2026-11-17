import { CROP_NAMES, t } from '../lib/i18n'

export default function MyFields({ fields, lang, onOpen, onDelete }) {
  if (!fields.length) return null
  return (
    <section className="my-fields">
      <h3>{t('myFields', lang)}</h3>
      <ul>
        {fields.map((f) => (
          <li key={f.id}>
            <button className="field-row" onClick={() => onOpen(f)}>
              <span className={`dot dot-${f.lastStatus ?? 'none'}`} aria-hidden="true" />
              <span className="field-name">{f.name || 'Field'}</span>
              <span className="muted small">{f.crop ? CROP_NAMES[f.crop][lang] : ''}</span>
            </button>
            <button className="btn-icon" title={t('delete', lang)} aria-label={t('delete', lang)}
                    onClick={() => onDelete(f.id)}>✕</button>
          </li>
        ))}
      </ul>
    </section>
  )
}
