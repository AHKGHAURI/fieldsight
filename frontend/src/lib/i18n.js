// Interface text in Urdu, Roman Urdu and English. Advice text itself comes from the backend.
// Urdu wording to be reviewed by a native speaker.

export const LANGS = [
  { id: 'ur', label: 'اردو', dir: 'rtl' },
  { id: 'roman_ur', label: 'Roman Urdu', dir: 'ltr' },
  { id: 'en', label: 'English', dir: 'ltr' },
]

const T = {
  addField: { ur: 'اپنا کھیت شامل کریں', roman_ur: 'Apna khet shamil karein', en: 'Add my field' },
  myFields: { ur: 'میرے کھیت', roman_ur: 'Mere khet', en: 'My fields' },
  drawHelp: {
    ur: 'نقشے پر اپنے کھیت تک جائیں، بائیں طرف کثیر الاضلاع کا بٹن دبائیں اور کھیت کے ہر کونے پر ٹیپ کریں۔ پہلے کونے پر دوبارہ ٹیپ کر کے ختم کریں۔',
    roman_ur: 'Naqshay par apne khet tak jayein, baayein taraf polygon ka button dabayein aur khet ke har konay par tap karein. Pehle konay par dobara tap kar ke khatam karein.',
    en: 'Move the map to your field, tap the polygon button on the left, then tap each corner of the field. Tap the first corner again to finish.',
  },
  useLocation: { ur: 'میری جگہ استعمال کریں', roman_ur: 'Meri jagah istemal karein', en: 'Use my location' },
  redraw: { ur: 'کھیت دوبارہ بنائیں', roman_ur: 'Khet dobara banayein', en: 'Redraw field' },
  fieldName: { ur: 'کھیت کا نام', roman_ur: 'Khet ka naam', en: 'Field name' },
  approxOk: { ur: 'اندازاً تاریخ بھی ٹھیک ہے', roman_ur: 'Andazan tareekh bhi theek hai', en: 'An approximate date is fine' },
  crop: { ur: 'فصل', roman_ur: 'Fasal', en: 'Crop' },
  sowingDate: { ur: 'بوائی کی تاریخ', roman_ur: 'Buwai ki tareekh', en: 'Sowing date' },
  soil: { ur: 'مٹی', roman_ur: 'Mitti', en: 'Soil' },
  notSure: { ur: 'معلوم نہیں', roman_ur: 'Maloom nahin', en: 'Not sure' },
  analyze: { ur: 'مشورہ لیں', roman_ur: 'Mashwara lein', en: 'Get advice' },
  analyzing: { ur: 'سیٹلائٹ تصاویر پڑھی جا رہی ہیں…', roman_ur: 'Satellite tasaveer parhi ja rahi hain…', en: 'Reading satellite images…' },
  firstTime: {
    ur: 'نئے کھیت کے لیے پہلی بار ایک سے دو منٹ لگ سکتے ہیں۔ اگلی بار جلدی ہوگا۔',
    roman_ur: 'Naye khet ke liye pehli baar aik se do minute lag sakte hain. Agli baar jaldi hoga.',
    en: 'The first time for a new field can take 1-2 minutes. Next time it is fast.',
  },
  play: { ur: 'سنیں', roman_ur: 'Sunein', en: 'Listen' },
  stop: { ur: 'روکیں', roman_ur: 'Rokein', en: 'Stop' },
  preparingVoice: { ur: 'آواز تیار ہو رہی ہے…', roman_ur: 'Awaz tayyar ho rahi hai…', en: 'Preparing voice…' },
  irrigated: { ur: 'میں نے پانی لگایا', roman_ur: 'Main ne pani lagaya', en: 'I irrigated' },
  irrigatedSaved: { ur: 'محفوظ ہو گیا، مشورہ تازہ کیا جا رہا ہے', roman_ur: 'Mehfooz ho gaya, mashwara taaza kiya ja raha hai', en: 'Saved, updating advice' },
  irrigateBy: { ur: 'پانی کب تک', roman_ur: 'Pani kab tak', en: 'Irrigate by' },
  today: { ur: 'آج', roman_ur: 'Aaj', en: 'Today' },
  noWaterWeek: { ur: 'اس ہفتے نہیں', roman_ur: 'Is haftay nahin', en: 'Not this week' },
  imageAge: { ur: 'سیٹلائٹ تصویر: {n} دن پرانی', roman_ur: 'Satellite tasveer: {n} din purani', en: 'Satellite image: {n} days old' },
  imageAge1: { ur: 'سیٹلائٹ تصویر: 1 دن پرانی', roman_ur: 'Satellite tasveer: 1 din purani', en: 'Satellite image: 1 day old' },
  imageAge0: { ur: 'سیٹلائٹ تصویر: آج کی', roman_ur: 'Satellite tasveer: aaj ki', en: 'Satellite image: today' },
  noImage: { ur: 'کوئی صاف تصویر نہیں', roman_ur: 'Koi saaf tasveer nahin', en: 'No clear image' },
  cropHealth: { ur: 'فصل کی صحت', roman_ur: 'Fasal ki sehat', en: 'Crop health' },
  waterInSoil: { ur: 'مٹی میں پانی کی کمی', roman_ur: 'Mitti mein pani ki kami', en: 'Water missing from soil' },
  weather: { ur: 'موسم', roman_ur: 'Mausam', en: 'Weather' },
  mapLayer: { ur: 'نقشہ', roman_ur: 'Naqsha', en: 'Map layer' },
  layerHealth: { ur: 'صحت', roman_ur: 'Sehat', en: 'Health' },
  layerZones: { ur: 'حصے', roman_ur: 'Hissay', en: 'Zones' },
  layerOff: { ur: 'بند', roman_ur: 'Band', en: 'Off' },
  about: { ur: 'طریقہ اور حدود', roman_ur: 'Tareeqa aur hudood', en: 'How it works' },
  bigText: { ur: 'بڑا متن', roman_ur: 'Bara matn', en: 'Big text' },
  back: { ur: 'واپس', roman_ur: 'Wapas', en: 'Back' },
  delete: { ur: 'حذف کریں', roman_ur: 'Hazf karein', en: 'Delete' },
  noVoice: {
    ur: 'اس فون میں اردو آواز موجود نہیں۔ متن پڑھیں یا رومن اردو منتخب کریں۔',
    roman_ur: 'Is phone mein Urdu awaz maujood nahin. Matn parhein.',
    en: 'This device has no Urdu voice. Please read the text.',
  },
  smallField: {
    ur: 'کھیت چھوٹا ہے، نتائج کم یقینی ہوں گے۔',
    roman_ur: 'Khet chhota hai, nataij kam yaqeeni honge.',
    en: 'Small field: results will be less reliable.',
  },
  wordingImproving: { ur: 'الفاظ بہتر کیے جا رہے ہیں…', roman_ur: 'Alfaz behtar kiye ja rahe hain…', en: 'Improving wording…' },
  error: { ur: 'کچھ غلط ہو گیا', roman_ur: 'Kuch ghalat ho gaya', en: 'Something went wrong' },
}

export const CROP_NAMES = {
  wheat: { ur: 'گندم', roman_ur: 'Gandum', en: 'Wheat' },
  rice: { ur: 'دھان', roman_ur: 'Dhaan', en: 'Rice' },
  cotton: { ur: 'کپاس', roman_ur: 'Kapaas', en: 'Cotton' },
  sugarcane: { ur: 'گنا', roman_ur: 'Ganna', en: 'Sugarcane' },
  maize: { ur: 'مکئی', roman_ur: 'Makai', en: 'Maize' },
}

export const SOIL_NAMES = {
  sandy: { ur: 'ریتلی', roman_ur: 'Retli', en: 'Sandy (light)' },
  loam: { ur: 'میرا', roman_ur: 'Maira', en: 'Loam (medium)' },
  clay: { ur: 'چکنی', roman_ur: 'Chikni', en: 'Clay (heavy)' },
}

export function t(key, lang, vars = {}) {
  const s = T[key]?.[lang] ?? T[key]?.en ?? key
  return Object.entries(vars).reduce((acc, [k, v]) => acc.replace(`{${k}}`, v), s)
}

export const MONTHS = {
  ur: ['جنوری', 'فروری', 'مارچ', 'اپریل', 'مئی', 'جون', 'جولائی', 'اگست', 'ستمبر', 'اکتوبر', 'نومبر', 'دسمبر'],
  en: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
}
MONTHS.roman_ur = MONTHS.en

/** "2026-11-22" -> "22 Nov" / "22 نومبر" (no timezone shifts: parsed as plain text). */
export function shortDate(iso, lang = 'en') {
  const [, m, d] = iso.split('-').map(Number)
  return `${d} ${MONTHS[lang][m - 1]}`
}
