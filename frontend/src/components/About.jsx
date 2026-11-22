import { t } from '../lib/i18n'

/** Method, assumptions, limits and credits (build guide sections 10.1 and 11.1), in the user's language.
    Urdu is kept pure Urdu: no English words and no Latin letters (the software list is in English only). */
const TEXT = {
  en: {
    title: 'How Fasal Nigehbaan works',
    steps: [
      ['Satellite', 'free Sentinel-2 images (10 m pixels, about every 5 days). Clouds, shadows and water are masked; crop health (NDVI) is computed for every clear image of your field. Sudden dips that recover are treated as haze.'],
      ['Zones', 'the latest clear image shows which parts of the field are weaker or stronger.'],
      ['Water', 'a soil-water balance (FAO-56): crop water use = crop factor × reference evapotranspiration (Open-Meteo), minus useful rain, plus your irrigations. When the water missing from the root zone reaches the readily available amount, it is time to irrigate.'],
      ['Rules', 'turn these into a green / yellow / red status with a confidence level.'],
      ['Wording', 'an AI model only rephrases the computed result in simple Urdu; every number is checked, and hand-written text is used if the check fails.'],
    ],
    limitsTitle: 'Limits',
    limits: [
      'Satellites see crop vigour, not soil moisture. Irrigation timing is a model estimate: confirm in the field.',
      'Small fields (under about 2 acres) have few pixels. Clouds and winter fog cause gaps.',
      'Crop factors and soil water capacity are textbook (FAO-56) values, not yet calibrated locally.',
      'The app only knows about irrigation you report with “I irrigated”.',
      'This is decision support, not a replacement for local agronomy advice.',
    ],
    creditsTitle: 'Data and credits',
    credits: [
      'Sentinel-2 imagery: Copernicus / ESA, via Element 84 Earth Search (AWS Open Data)',
      'Weather and evapotranspiration: Open-Meteo (CC BY 4.0)',
      'Basemap: Esri World Imagery',
      'Crop coefficients: FAO Irrigation and Drainage Paper 56',
      'Wording: Google Gemini (Groq as backup)',
      'Software: FastAPI, rasterio, pystac-client, React, Leaflet, Leaflet-Geoman, Recharts',
    ],
  },
  ur: {
    title: 'فصل نگہبان کیسے کام کرتا ہے',
    steps: [
      ['مصنوعی سیارے کی تصویریں', 'یورپی خلائی ادارے کی مفت تصویریں تقریباً ہر پانچ دن بعد آتی ہیں، اور ان کا ہر نقطہ دس میٹر زمین دکھاتا ہے۔ بادل، سائے اور پانی الگ کر دیے جاتے ہیں، اور ہر صاف تصویر سے آپ کے کھیت میں فصل کی صحت ناپی جاتی ہے۔ اچانک کمی جو جلد ٹھیک ہو جائے، دھند سمجھی جاتی ہے۔'],
      ['کھیت کے حصے', 'تازہ ترین صاف تصویر بتاتی ہے کہ کھیت کا کون سا حصہ کمزور ہے اور کون سا مضبوط۔'],
      ['پانی کا حساب', 'موسم کی معلومات سے اندازہ لگایا جاتا ہے کہ فصل روزانہ کتنا پانی استعمال کرتی ہے۔ اس میں سے کارآمد بارش اور آپ کا لگایا ہوا پانی گھٹایا جاتا ہے۔ جب جڑوں والی مٹی میں اتنا پانی کم ہو جائے کہ فصل کو پانی لینے میں مشکل ہونے لگے، تو پانی لگانے کا وقت ہو جاتا ہے۔'],
      ['اصول', 'ان سب باتوں سے سبز، پیلی یا سرخ حالت بنتی ہے، اور ساتھ بتایا جاتا ہے کہ اس بات کا یقین کتنا ہے۔'],
      ['الفاظ', 'مصنوعی ذہانت صرف حساب شدہ نتیجے کو آسان اردو میں لکھتی ہے۔ ہر عدد جانچا جاتا ہے، اور اگر جانچ میں غلطی نکلے تو پہلے سے لکھی ہوئی عبارت دکھائی جاتی ہے۔'],
    ],
    limitsTitle: 'حدود',
    limits: [
      'مصنوعی سیارہ فصل کی طاقت دیکھتا ہے، مٹی کی نمی نہیں۔ پانی لگانے کا وقت ایک اندازہ ہے، اس لیے کھیت میں جا کر تصدیق کریں۔',
      'چھوٹے کھیت، یعنی تقریباً دو ایکڑ سے کم، تصویر میں بہت کم نقطوں پر آتے ہیں۔ بادل اور سردیوں کی دھند سے تصویروں میں وقفے آ جاتے ہیں۔',
      'فصل اور مٹی کے پانی کے اعداد کتابی ہیں، ابھی مقامی طور پر جانچے نہیں گئے۔',
      'یہ نظام صرف اسی پانی کے بارے میں جانتا ہے جو آپ «میں نے پانی لگایا» دبا کر بتاتے ہیں۔',
      'یہ صرف فیصلے میں مدد ہے، مقامی زرعی ماہر کے مشورے کا متبادل نہیں۔',
    ],
    creditsTitle: 'معلومات کے ذرائع',
    credits: [
      'مصنوعی سیارے کی تصویریں: یورپی خلائی ادارہ (کوپرنیکس)',
      'موسم اور پانی کا استعمال: اوپن میٹیو',
      'نقشہ: ایزری',
      'فصل کے اعداد: اقوامِ متحدہ کا ادارۂ خوراک و زراعت',
      'الفاظ: گوگل جیمنائی، اور اس کے متبادل کے طور پر گروک',
    ],
  },
  roman_ur: {
    title: 'Fasal Nigehbaan kaise kaam karta hai',
    steps: [
      ['Satellite tasveerein', 'Europe ki khalai idaray ki muft tasveerein taqreeban har paanch din baad aati hain, aur un ka har nuqta das meter zameen dikhata hai. Baadal, saaye aur pani alag kar diye jaate hain, aur har saaf tasveer se aap ke khet mein fasal ki sehat naapi jaati hai. Achanak kami jo jald theek ho jaye, dhund samjhi jaati hai.'],
      ['Khet ke hissay', 'Taaza tareen saaf tasveer batati hai ke khet ka kaun sa hissa kamzor hai aur kaun sa mazboot.'],
      ['Pani ka hisaab', 'Mausam ki maloomat se andaza lagaya jaata hai ke fasal rozana kitna pani istemal karti hai. Is mein se kaar-aamad baarish aur aap ka lagaya hua pani ghataya jaata hai. Jab jaron wali mitti mein itna pani kam ho jaye ke fasal ko pani lene mein mushkil hone lage, to pani lagane ka waqt ho jaata hai.'],
      ['Usool', 'In sab baaton se sabz, peeli ya surkh haalat banti hai, aur saath bataya jaata hai ke is baat ka yaqeen kitna hai.'],
      ['Alfaaz', 'AI sirf hisaab shuda nateeje ko aasaan Urdu mein likhta hai. Har adad jaancha jaata hai, aur agar jaanch mein ghalti nikle to pehle se likhi hui ibarat dikhayi jaati hai.'],
    ],
    limitsTitle: 'Hudood',
    limits: [
      'Satellite fasal ki taaqat dekhta hai, mitti ki nami nahin. Pani lagane ka waqt aik andaza hai, is liye khet mein ja kar tasdeeq karein.',
      'Chhotay khet, yaani taqreeban do acre se kam, tasveer mein bohat kam nuqton par aate hain. Baadal aur sardiyon ki dhund se tasveeron mein waqfay aa jaate hain.',
      'Fasal aur mitti ke pani ke adad kitaabi hain, abhi maqami tor par jaanche nahin gaye.',
      'App sirf usi pani ke baare mein jaanti hai jo aap “Main ne pani lagaya” daba kar batate hain.',
      'Yeh sirf faislay mein madad hai, maqami zarai mahir ke mashwaray ka mutabadil nahin.',
    ],
    creditsTitle: 'Maloomat ke zaraye',
    credits: [
      'Satellite tasveerein: Copernicus / ESA (Sentinel-2), Element 84 Earth Search ke zariye',
      'Mausam aur pani ka istemal: Open-Meteo (CC BY 4.0)',
      'Naqsha: Esri World Imagery',
      'Fasal ke adad: FAO Irrigation and Drainage Paper 56',
      'Alfaaz: Google Gemini (mutabadil: Groq)',
    ],
  },
}

export default function About({ onBack, lang }) {
  const c = TEXT[lang] ?? TEXT.en
  const cls = lang === 'ur' ? 'urdu' : undefined
  return (
    <article className="about">
      <button className="btn" onClick={onBack}>{t('back', lang)}</button>
      <h2 className={cls}>{c.title}</h2>
      <ol className={cls}>
        {c.steps.map(([head, body]) => <li key={head}><strong>{head}:</strong> {body}</li>)}
      </ol>
      <h3 className={cls}>{c.limitsTitle}</h3>
      <ul className={cls}>{c.limits.map((x) => <li key={x}>{x}</li>)}</ul>
      <h3 className={cls}>{c.creditsTitle}</h3>
      <ul className={cls}>{c.credits.map((x) => <li key={x}>{x}</li>)}</ul>
    </article>
  )
}
