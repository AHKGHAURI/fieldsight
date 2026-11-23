import { t } from '../lib/i18n'
import Icon from './Icon'

/** Method, assumptions, limits and credits, in the farmer's language (credits stay in English: they are names). */
const TEXT = {
  ur: {
    title: 'فصل نگہبان کیسے کام کرتا ہے',
    steps: [
      ['سیٹلائٹ', 'یورپی خلائی ادارے کی مفت تصاویر، تقریباً ہر پانچ دن بعد۔ بادل، سائے اور پانی ہٹا کر ہر صاف تصویر سے فصل کی صحت ناپی جاتی ہے۔ اچانک کمی جو فوراً ٹھیک ہو جائے، دھند سمجھی جاتی ہے۔'],
      ['حصے', 'تازہ صاف تصویر بتاتی ہے کہ کھیت کا کون سا حصہ کمزور ہے اور کون سا مضبوط۔'],
      ['پانی', 'مٹی میں پانی کا روزانہ حساب: فصل جتنا پانی پیتی ہے اور دھوپ جتنا اڑاتی ہے، اس میں سے کام آنے والی بارش اور آپ کا لگایا ہوا پانی نکالا جاتا ہے۔ جب جڑوں کے پاس پانی کی کمی حد تک پہنچے تو پانی لگانے کا وقت ہے۔ یہ طریقہ اقوامِ متحدہ کے ادارۂ خوراک و زراعت کا ہے۔'],
      ['اصول', 'یہ سب مل کر سبز، پیلا یا سرخ حال بناتے ہیں، ساتھ یقین کا درجہ اور وجہ۔'],
      ['الفاظ', 'مصنوعی ذہانت صرف حساب شدہ نتیجے کو آسان اردو میں لکھتی ہے۔ ہر عدد جانچا جاتا ہے، اور غلطی ہو تو پہلے سے لکھی عبارت استعمال ہوتی ہے۔'],
    ],
    limitsTitle: 'حدود',
    limits: [
      'سیٹلائٹ فصل کی تازگی دیکھتا ہے، مٹی کی نمی نہیں۔ پانی کا وقت ایک اندازہ ہے، کھیت میں جا کر تصدیق کریں۔',
      'دو ایکڑ سے چھوٹے کھیت میں تصویر کے ٹکڑے کم ہوتے ہیں۔ بادل اور سردیوں کی دھند سے وقفے آتے ہیں۔',
      'فصل اور مٹی کے اعداد کتابی ہیں، ابھی مقامی طور پر جانچے نہیں گئے۔',
      'ایپ کو صرف وہی پانی معلوم ہے جو آپ بتائیں۔ آخری پانی کی تاریخ نہ ہو تو ایپ پانی کا وقت نہیں بتاتی، پوچھتی ہے۔',
      'یہ مشورہ ہے، زرعی ماہر کی رائے کا متبادل نہیں۔',
    ],
    creditsTitle: 'ذرائع اور شکریہ',
  },
  roman_ur: {
    title: 'Fasal Nigehbaan kaise kaam karta hai',
    steps: [
      ['Satellite', 'Europe ke khalai idaray ki muft tasaveer, taqreeban har 5 din baad. Badal, saaye aur pani hata kar har saaf tasveer se fasal ki sehat naapi jati hai. Achanak kami jo foran theek ho jaye, dhund samjhi jati hai.'],
      ['Hissay', 'Taaza saaf tasveer batati hai ke khet ka kaun sa hissa kamzor hai aur kaun sa mazboot.'],
      ['Pani', 'Mitti mein pani ka rozana hisaab: fasal jitna pani peeti hai aur dhoop jitna urati hai, us mein se kaam aane wali barish aur aap ka lagaya hua pani nikala jata hai. Jab jaron ke paas pani ki kami had tak pohnche to pani lagane ka waqt hai. Yeh tareeqa Aqwam-e-Muttahida ke idara-e-khurak-o-zara\'at (FAO) ka hai.'],
      ['Usool', 'Yeh sab mil kar sabz, peela ya laal haal banate hain, saath yaqeen ka darja aur wajah.'],
      ['Alfaz', 'Masnooi zehanat sirf hisaab shuda nateeje ko aasan Urdu mein likhti hai. Har adad jaancha jata hai, aur ghalti ho to pehle se likhi ibarat istemal hoti hai.'],
    ],
    limitsTitle: 'Hudood',
    limits: [
      'Satellite fasal ki taazgi dekhta hai, mitti ki nami nahin. Pani ka waqt aik andaza hai, khet mein ja kar tasdeeq karein.',
      '2 acre se chhotay khet mein tasveer ke tukray kam hote hain. Badal aur sardiyon ki dhund se waqfay aate hain.',
      'Fasal aur mitti ke adaad kitabi hain, abhi maqami tor par jaanche nahin gaye.',
      'App ko sirf wohi pani maloom hai jo aap batayein. Aakhri pani ki tareekh na ho to app pani ka waqt nahin batati, poochti hai.',
      'Yeh mashwara hai, zarai mahir ki raye ka mutabadil nahin.',
    ],
    creditsTitle: 'Zaraye aur shukriya',
  },
  en: {
    title: 'How Fasal Nigehbaan works',
    steps: [
      ['Satellite', 'Free Sentinel-2 images (10 m pixels, about every 5 days). Clouds, shadows and water are masked; crop health (NDVI) is computed for every clear image of your field. Sudden dips that recover are treated as haze.'],
      ['Zones', 'The latest clear image shows which parts of the field are weaker or stronger.'],
      ['Water', 'A daily soil-water balance (FAO-56): crop water use = crop factor × reference evapotranspiration (Open-Meteo), minus useful rain, plus your irrigations. When the water missing from the root zone reaches the readily available amount, it is time to irrigate.'],
      ['Rules', 'These are turned into a green / yellow / red status, with a confidence level and the reasons.'],
      ['Wording', 'An AI model only rephrases the computed result in simple Urdu; every number is checked, and hand-written text is used if the check fails.'],
    ],
    limitsTitle: 'Limits',
    limits: [
      'Satellites see crop vigour, not soil moisture. Irrigation timing is a model estimate: confirm in the field.',
      'Small fields (under about 2 acres) have few pixels. Clouds and winter fog cause gaps.',
      'Crop factors and soil water capacity are textbook (FAO-56) values, not yet calibrated locally.',
      'The app only knows the irrigation you report. Without a last-irrigation date it asks instead of guessing a watering date.',
      'This is decision support, not a replacement for local agronomy advice.',
    ],
    creditsTitle: 'Data and credits',
  },
}

const CREDITS = [
  'Sentinel-2 imagery: Copernicus / ESA, via Element 84 Earth Search (AWS Open Data)',
  'Weather and evapotranspiration: Open-Meteo (CC BY 4.0)',
  'Basemap: Esri World Imagery',
  'Crop coefficients: FAO Irrigation and Drainage Paper 56',
  'Wording and voice: Google Gemini (Groq as backup)',
  'Software: FastAPI, rasterio, pystac-client, React, Leaflet, Leaflet-Geoman, Recharts',
]

export default function About({ onBack, lang }) {
  const x = TEXT[lang] ?? TEXT.en
  const isUrdu = lang === 'ur'
  return (
    <article className={`about ${isUrdu ? 'urdu' : ''}`} dir={isUrdu ? 'rtl' : 'ltr'}>
      <button className="btn" onClick={onBack}><Icon name="arrowLeft" size={18} /> {t('back', lang)}</button>
      <h2>{x.title}</h2>
      <ol>
        {x.steps.map(([head, body]) => <li key={head}><strong>{head}:</strong> {body}</li>)}
      </ol>
      <h3>{x.limitsTitle}</h3>
      <ul>{x.limits.map((l) => <li key={l}>{l}</li>)}</ul>
      {/* Credits are names of data sources and software: kept in their original (English) form */}
      <details>
        <summary>{x.creditsTitle}</summary>
        <ul lang="en" dir="ltr" className="credits">{CREDITS.map((c) => <li key={c}>{c}</li>)}</ul>
      </details>
    </article>
  )
}
