import { CROP_NAMES, SOIL_NAMES, t } from '../lib/i18n'
import { formIrrigation, setFormIrrigation } from '../lib/irrigation'
import { todayIso } from '../lib/storage'

/** Crop, sowing date and soil for the drawn field. Sowing date may be approximate. */
export default function FieldForm({ field, onChange, onSubmit, lang, busy }) {
  const set = (k) => (e) => onChange({ ...field, [k]: e.target.value })
  return (
    <form className="field-form" onSubmit={(e) => { e.preventDefault(); onSubmit() }}>
      <label>
        <span>{t('fieldName', lang)}</span>
        <input value={field.name ?? ''} onChange={set('name')} maxLength={40} />
      </label>
      <label>
        <span>{t('crop', lang)}</span>
        <select value={field.crop ?? ''} onChange={set('crop')}>
          <option value="">{t('notSure', lang)}</option>
          {Object.entries(CROP_NAMES).map(([id, names]) => <option key={id} value={id}>{names[lang]}</option>)}
        </select>
      </label>
      <label>
        <span>{t('sowingDate', lang)}</span>
        <input type="date" value={field.sowingDate ?? ''} max={todayIso()} onChange={set('sowingDate')} />
        <small className="muted">{t('approxOk', lang)}</small>
      </label>
      <label>
        <span>{t('lastIrrigation', lang)}</span>
        <input type="date" value={formIrrigation(field)} min={field.sowingDate || undefined} max={todayIso()}
               onChange={(e) => onChange(setFormIrrigation(field, e.target.value))} />
        <small className="muted">{t('lastIrrigationHelp', lang)}</small>
      </label>
      <label>
        <span>{t('soil', lang)}</span>
        <select value={field.soil ?? 'loam'} onChange={set('soil')}>
          {Object.entries(SOIL_NAMES).map(([id, names]) => <option key={id} value={id}>{names[lang]}</option>)}
        </select>
      </label>
      <button className="btn btn-primary btn-big" type="submit" disabled={busy}>
        {busy ? t('analyzing', lang) : t('analyze', lang)}
      </button>
    </form>
  )
}
