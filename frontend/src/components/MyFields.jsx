import { m2ToAcres, polygonAreaM2 } from '../lib/geo'
import { CROP_NAMES, t } from '../lib/i18n'
import Icon from './Icon'

const STATUS_KEY = { green: 'statusGreen', yellow: 'statusYellow', red: 'statusRed' }

/** Cards for every saved field: name, crop and size, last known status, open and delete. */
export default function MyFields({ fields, lang, today, nameOf = (f) => f.name, onOpen, onDelete, onAdd, hoverId, onHover }) {
  if (!fields.length) {
    return (
      <div className="empty">
        <span className="empty-icon"><Icon name="leaf" size={26} /></span>
        <strong>{t('noFields', lang)}</strong>
        <p className="muted">{t('noFieldsHelp', lang)}</p>
        <button className="btn-primary" onClick={onAdd}><Icon name="plus" size={18} /> {t('addField', lang)}</button>
      </div>
    )
  }
  return (
    <ul className="field-list">
      {fields.map((f) => {
        const acres = f.polygon ? m2ToAcres(polygonAreaM2(f.polygon)) : null
        const meta = [f.crop && CROP_NAMES[f.crop]?.[lang], acres != null && `${acres.toFixed(1)} ${t('acres', lang)}`].filter(Boolean).join(' · ')
        return (
          <li key={f.id} onMouseEnter={() => onHover?.(f.id)} onMouseLeave={() => onHover?.(null)}>
            <button className={`field-card ${f.id === hoverId ? 'hl' : ''}`} onClick={() => onOpen(f)}
                    onFocus={() => onHover?.(f.id)} onBlur={() => onHover?.(null)}>
              <span className={`dot dot-${f.lastStatus ?? 'none'}`} aria-hidden="true" />
              <span className="field-text">
                <strong>{nameOf(f) || 'Field'}</strong>
                <small className="muted">{meta}</small>
                {f.lastChecked === today && (
                  <small className="checked-today"><Icon name="check" size={14} /> {t('checkedToday', lang)}</small>
                )}
              </span>
              {f.lastStatus && <span className={`tag tag-${f.lastStatus}`}>{t(STATUS_KEY[f.lastStatus], lang)}</span>}
              <Icon name="chevron" size={18} />
            </button>
            <button className="icon-btn danger" title={t('delete', lang)} aria-label={t('delete', lang)} onClick={() => onDelete(f.id)}>
              <Icon name="trash" size={18} />
            </button>
          </li>
        )
      })}
    </ul>
  )
}
