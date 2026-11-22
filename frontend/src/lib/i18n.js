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
  // farmer view of the charts
  soilWater: { ur: 'مٹی میں پانی', roman_ur: 'Mitti mein pani', en: 'Water in the soil' },
  waterLeft: { ur: '{n}٪ پانی باقی ہے', roman_ur: '{n}% pani baqi hai', en: '{n}% water left' },
  waterLater: { ur: '{d} دن بعد: {n}٪', roman_ur: '{d} din baad: {n}%', en: 'In {d} days: {n}%' },
  irrigateMark: { ur: 'پانی لگانے کی حد', roman_ur: 'Pani lagane ki had', en: 'Irrigate at this line' },
  meterFull: { ur: 'بھرا ہوا', roman_ur: 'Bhara hua', en: 'Full' },
  meterEmpty: { ur: 'خالی', roman_ur: 'Khali', en: 'Empty' },
  healthUp: { ur: 'پچھلے تین ہفتوں میں بہتر ہوئی', roman_ur: 'Pichhlay teen hafton mein behtar hui', en: 'Better than 3 weeks ago' },
  healthSame: { ur: 'تین ہفتوں سے ویسی ہی ہے', roman_ur: 'Teen hafton se wesi hi hai', en: 'About the same as 3 weeks ago' },
  healthDown: { ur: 'پچھلے تین ہفتوں میں کمزور ہوئی', roman_ur: 'Pichhlay teen hafton mein kamzor hui', en: 'Weaker than 3 weeks ago' },
  healthFew: { ur: 'ابھی کافی صاف تصویریں نہیں', roman_ur: 'Abhi kaafi saaf tasveerein nahin', en: 'Not enough clear images yet' },
  tomorrow: { ur: 'کل', roman_ur: 'Kal', en: 'Tmrw' },
  rainNote: { ur: 'بارش ملی میٹر میں', roman_ur: 'Barish mm mein', en: 'Rain in mm' },
  moreCharts: { ur: 'مکمل تفصیل دیکھیں', roman_ur: 'Mukammal tafseel dekhein', en: 'Show detailed charts' },
  lgSmoothed: { ur: 'اوسط', roman_ur: 'Ausat', en: 'Smoothed' },
  lgClear: { ur: 'صاف تصویر', roman_ur: 'Saaf tasveer', en: 'Clear image' },
  lgHaze: { ur: 'دھند', roman_ur: 'Dhund', en: 'Haze' },
  lgRain: { ur: 'بارش', roman_ur: 'Barish', en: 'Rain' },
  lgMissing: { ur: 'پانی کی کمی', roman_ur: 'Pani ki kami', en: 'Water missing' },
  lgIrrigate: { ur: 'پانی لگائیں', roman_ur: 'Pani lagayein', en: 'Irrigate' },
  unitMm: { ur: 'ملی میٹر', roman_ur: 'mm', en: 'mm' },
  weather: { ur: 'موسم', roman_ur: 'Mausam', en: 'Weather' },
  mapLayer: { ur: 'نقشہ', roman_ur: 'Naqsha', en: 'Map layer' },
  layerHealth: { ur: 'صحت', roman_ur: 'Sehat', en: 'Health' },
  layerZones: { ur: 'حصے', roman_ur: 'Hissay', en: 'Zones' },
  legendLow: { ur: 'کم ہریالی', roman_ur: 'Kam hariyali', en: 'Little green' },
  legendHigh: { ur: 'گھنی ہریالی', roman_ur: 'Ghani hariyali', en: 'Dense green' },
  yourField: { ur: 'آپ کا کھیت', roman_ur: 'Aap ka khet', en: 'Your field' },
  zoneWeak: { ur: 'کمزور حصہ', roman_ur: 'Kamzor hissa', en: 'Weaker part' },
  zoneNormal: { ur: 'عام', roman_ur: 'Aam', en: 'Normal' },
  zoneStrong: { ur: 'مضبوط حصہ', roman_ur: 'Mazboot hissa', en: 'Stronger part' },
  zoneNote: { ur: 'اسی کھیت کے باقی حصوں کے مقابلے میں', roman_ur: 'Isi khet ke baqi hisson ke muqablay mein', en: 'Compared with the rest of this field' },
  layerOff: { ur: 'بند', roman_ur: 'Band', en: 'Off' },
  about: { ur: 'طریقہ اور حدود', roman_ur: 'Tareeqa aur hudood', en: 'How it works' },
  colorSafe: { ur: 'رنگ کوری کے لیے رنگ', roman_ur: 'Rang kori ke liye rang', en: 'Colour-blind colours' },
  theme: { ur: 'روشنی', roman_ur: 'Roshni', en: 'Display' },
  themeLight: { ur: 'روشن', roman_ur: 'Roshan', en: 'Light' },
  themeDark: { ur: 'اندھیرا', roman_ur: 'Andhera', en: 'Dark' },
  themeAuto: { ur: 'خودکار', roman_ur: 'Khud', en: 'Auto' },
  connOffline: { ur: 'نظام سے رابطہ نہیں ہو رہا۔ تھوڑی دیر بعد دوبارہ کوشش کریں۔', roman_ur: 'Nizam se rabta nahin ho raha. Internet dekhein aur dobara koshish karein.', en: "Can't reach the server. Check your internet and try again." },
  connDegraded: { ur: 'مصنوعی سیارے یا موسم کی معلومات ابھی نہیں مل رہیں، نتیجے پرانے ہو سکتے ہیں۔', roman_ur: 'Satellite ya mausam ki maloomat abhi nahin mil rahi, nateeje purane ho sakte hain.', en: 'Satellite or weather data is not coming through right now; results may be out of date.' },
  tryAgain: { ur: 'دوبارہ کوشش کریں', roman_ur: 'Dobara koshish', en: 'Try again' },
  textTip: { ur: 'کیا لکھائی پڑھنے میں مشکل ہے؟', roman_ur: 'Kya likhai parhne mein mushkil hai?', en: 'Is the text hard to read?' },
  noThanks: { ur: 'نہیں، شکریہ', roman_ur: 'Nahin, shukriya', en: 'No thanks' },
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
  // ---- accounts / login ----
  authTagline: { ur: 'آپ کے کھیت کی صحت، آسمان سے', roman_ur: 'Aap ke khet ki sehat, aasman se', en: 'Your field’s health, seen from space' },
  authSub: {
    ur: 'سیٹلائٹ کی تصاویر دیکھ کر بتاتے ہیں کہ فصل ٹھیک ہے یا نہیں اور پانی کب لگانا ہے۔',
    roman_ur: 'Satellite ki tasaveer dekh kar batatay hain ke fasal theek hai ya nahin aur pani kab lagana hai.',
    en: 'We read satellite images to tell you if your crop is healthy and when it needs water.',
  },
  pixelCaption: { ur: 'ہر چوکور = کھیت کا 10 میٹر', roman_ur: 'Har chokor = khet ka 10 meter', en: 'Each square = 10 m of field' },
  login: { ur: 'لاگ اِن', roman_ur: 'Log in', en: 'Log in' },
  signup: { ur: 'نیا اکاؤنٹ بنائیں', roman_ur: 'Naya account banayein', en: 'Create account' },
  logout: { ur: 'لاگ آؤٹ', roman_ur: 'Log out', en: 'Log out' },
  yourName: { ur: 'آپ کا نام', roman_ur: 'Aap ka naam', en: 'Your name' },
  phoneOrEmail: { ur: 'فون نمبر یا ای میل', roman_ur: 'Phone number ya email', en: 'Phone number or email' },
  password: { ur: 'پاس ورڈ', roman_ur: 'Password', en: 'Password' },
  passwordHint: { ur: 'کم از کم 6 حروف', roman_ur: 'Kam az kam 6 huroof', en: 'At least 6 characters' },
  showPassword: { ur: 'دکھائیں', roman_ur: 'Dikhayein', en: 'Show' },
  hidePassword: { ur: 'چھپائیں', roman_ur: 'Chhupayein', en: 'Hide' },
  haveAccount: { ur: 'پہلے سے اکاؤنٹ ہے؟', roman_ur: 'Pehle se account hai?', en: 'Already have an account?' },
  noAccount: { ur: 'اکاؤنٹ نہیں ہے؟', roman_ur: 'Account nahin hai?', en: 'New here?' },
  guest: { ur: 'بغیر اکاؤنٹ کے آزمائیں', roman_ur: 'Bina account ke azmayein', en: 'Try without an account' },
  guestNote: {
    ur: 'آپ کے کھیت صرف اسی فون میں محفوظ رہیں گے۔',
    roman_ur: 'Aap ke khet sirf isi phone mein mehfooz rahein ge.',
    en: 'Your fields stay on this device only.',
  },
  errName: { ur: 'اپنا نام لکھیں۔', roman_ur: 'Apna naam likhein.', en: 'Enter your name.' },
  errIdentifier: { ur: 'درست فون نمبر یا ای میل لکھیں۔', roman_ur: 'Durust phone number ya email likhein.', en: 'Enter a valid phone number or email.' },
  errPassword: { ur: 'پاس ورڈ کم از کم 6 حروف کا ہو۔', roman_ur: 'Password kam az kam 6 huroof ka ho.', en: 'Password must be at least 6 characters.' },
  errExists: { ur: 'یہ نمبر یا ای میل پہلے سے رجسٹرڈ ہے۔ لاگ اِن کریں۔', roman_ur: 'Yeh number ya email pehle se registered hai. Log in karein.', en: 'This number or email is already registered. Log in instead.' },
  errCredentials: { ur: 'نمبر/ای میل یا پاس ورڈ غلط ہے۔', roman_ur: 'Number/email ya password ghalat hai.', en: 'Wrong number/email or password.' },
  greeting: { ur: 'السلام علیکم، {name}', roman_ur: 'Assalam o Alaikum, {name}', en: 'Hello, {name}' },
  guestUser: { ur: 'مہمان', roman_ur: 'Mehmaan', en: 'Guest' },
  signInToSave: { ur: 'لاگ اِن کریں', roman_ur: 'Log in karein', en: 'Log in' },
  stepDraw: { ur: 'کھیت بنائیں', roman_ur: 'Khet banayein', en: 'Draw field' },
  stepDetails: { ur: 'تفصیل', roman_ur: 'Tafseel', en: 'Details' },
  daysAfterSowing: { ur: 'بوائی کو {n} دن', roman_ur: 'Buwai ko {n} din', en: 'Day {n} after sowing' },
  welcomeBack: { ur: 'خوش آمدید', roman_ur: 'Khush aamdeed', en: 'Welcome back' },
  loginSub: { ur: 'اپنے کھیت دیکھنے کے لیے لاگ اِن کریں۔', roman_ur: 'Apne khet dekhne ke liye log in karein.', en: 'Log in to see your fields.' },
  signupTitle: { ur: 'نیا اکاؤنٹ', roman_ur: 'Naya account', en: 'Create your account' },
  signupSub: { ur: 'ایک منٹ میں اکاؤنٹ بنائیں۔', roman_ur: 'Aik minute mein account banayein.', en: 'It takes about a minute.' },
  forgotPassword: { ur: 'پاس ورڈ بھول گئے؟', roman_ur: 'Password bhool gaye?', en: 'Forgot password?' },
  resetTitle: { ur: 'پاس ورڈ دوبارہ بنائیں', roman_ur: 'Password dobara banayein', en: 'Reset your password' },
  resetSub: {
    ur: 'اپنا نمبر یا ای میل اور وہ ریکوری کوڈ لکھیں جو اکاؤنٹ بناتے وقت ملا تھا۔',
    roman_ur: 'Apna number ya email aur woh recovery code likhein jo account banatay waqt mila tha.',
    en: 'Enter your number or email and the recovery code you got when you made your account.',
  },
  recoveryCode: { ur: 'ریکوری کوڈ', roman_ur: 'Recovery code', en: 'Recovery code' },
  newPassword: { ur: 'نیا پاس ورڈ', roman_ur: 'Naya password', en: 'New password' },
  resetButton: { ur: 'پاس ورڈ تبدیل کریں', roman_ur: 'Password tabdeel karein', en: 'Set new password' },
  backToLogin: { ur: 'واپس لاگ اِن پر', roman_ur: 'Wapas log in par', en: 'Back to log in' },
  forgotNumber: { ur: 'نمبر یا ای میل بھی بھول گئے؟', roman_ur: 'Number ya email bhi bhool gaye?', en: 'Forgot your number or email too?' },
  forgotNumberHelp: {
    ur: 'اکاؤنٹ ابھی صرف اسی فون یا براؤزر میں محفوظ ہے، اس لیے ہم اسے ڈھونڈ نہیں سکتے۔ نیا اکاؤنٹ بنائیں یا بغیر اکاؤنٹ کے آزمائیں۔',
    roman_ur: 'Account abhi sirf isi phone ya browser mein mehfooz hai, is liye hum isay dhoond nahin saktay. Naya account banayein ya bina account ke azmayein.',
    en: 'Accounts are stored on this device only, so we cannot look it up. Create a new account or try without one.',
  },
  saveCodeTitle: { ur: 'اپنا ریکوری کوڈ محفوظ کریں', roman_ur: 'Apna recovery code mehfooz karein', en: 'Save your recovery code' },
  saveCodeHelp: {
    ur: 'پاس ورڈ بھولنے پر اسی کوڈ سے نیا پاس ورڈ بنے گا۔ اسے کاغذ پر لکھ لیں یا اسکرین شاٹ لے لیں۔ یہ دوبارہ نہیں دکھایا جائے گا۔',
    roman_ur: 'Password bhoolne par isi code se naya password banay ga. Isay kaghaz par likh lein ya screenshot le lein. Yeh dobara nahin dikhaya jaye ga.',
    en: 'If you forget your password, this code lets you set a new one. Write it down or take a screenshot. It will not be shown again.',
  },
  copyCode: { ur: 'کوڈ کاپی کریں', roman_ur: 'Code copy karein', en: 'Copy code' },
  copyManual: { ur: 'کوڈ چن لیا گیا ہے، اب خود نقل کریں', roman_ur: 'Code select ho gaya, ab khud copy karein', en: 'Code selected: copy it yourself' },
  copied: { ur: 'کاپی ہو گیا', roman_ur: 'Copy ho gaya', en: 'Copied' },
  savedCode: { ur: 'میں نے کوڈ محفوظ کر لیا', roman_ur: 'Main ne code mehfooz kar liya', en: 'I saved my code' },
  errRecovery: { ur: 'نمبر/ای میل یا ریکوری کوڈ غلط ہے۔', roman_ur: 'Number/email ya recovery code ghalat hai.', en: 'Wrong number/email or recovery code.' },
  or: { ur: 'یا', roman_ur: 'ya', en: 'or' },
  sampleTag: { ur: 'مثال', roman_ur: 'Misaal', en: 'Example' },
  acres: { ur: 'ایکڑ', roman_ur: 'acre', en: 'acres' },
  statusGreen: { ur: 'ٹھیک', roman_ur: 'Theek', en: 'Healthy' },
  statusYellow: { ur: 'دھیان دیں', roman_ur: 'Dhyan dein', en: 'Watch' },
  statusRed: { ur: 'فوری توجہ', roman_ur: 'Foran tawajjo', en: 'Needs attention' },
  noFields: { ur: 'ابھی کوئی کھیت نہیں', roman_ur: 'Abhi koi khet nahin', en: 'No fields yet' },
  noFieldsHelp: { ur: 'نقشے پر اپنا پہلا کھیت بنائیں۔', roman_ur: 'Naqshay par apna pehla khet banayein.', en: 'Draw your first field on the map.' },
  navDashboard: { ur: 'ڈیش بورڈ', roman_ur: 'Dashboard', en: 'Dashboard' },
  menu: { ur: 'مینو', roman_ur: 'Menu', en: 'Menu' },
  settings: { ur: 'ترتیبات', roman_ur: 'Settings', en: 'Settings' },
  mapBigger: { ur: 'نقشہ بڑا کریں', roman_ur: 'Naqsha bara karein', en: 'Bigger map' },
  mapSmaller: { ur: 'نقشہ چھوٹا کریں', roman_ur: 'Naqsha chhota karein', en: 'Smaller map' },
  showMap: { ur: 'نقشہ دیکھیں', roman_ur: 'Naqsha dekhein', en: 'Show map' },
  showPanel: { ur: 'تفصیل کھولیں', roman_ur: 'Tafseel kholein', en: 'Open details' },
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

export const WEEKDAYS = {
  ur: ['اتوار', 'پیر', 'منگل', 'بدھ', 'جمعرات', 'جمعہ', 'ہفتہ'],
  roman_ur: ['Itwar', 'Peer', 'Mangal', 'Budh', 'Jumeraat', 'Juma', 'Hafta'],
  en: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'],
}

/** Texts for the map's polygon-drawing tool (Leaflet-Geoman). Only the polygon tool is used.
    Every language sets all seven texts, English included: Geoman's setLang merges into (and so
    overwrites) its built-in English, so English must be set explicitly too. */
export const DRAW_TEXT = {
  en: {
    buttonTitles: { drawPolyButton: 'Draw my field' },
    tooltips: {
      firstVertex: 'Click to place the first corner',
      continueLine: 'Click to place the next corner',
      finishPoly: 'Click the first corner to finish',
    },
    actions: { finish: 'Finish', removeLastVertex: 'Remove last corner', cancel: 'Cancel' },
  },
  ur: {
    buttonTitles: { drawPolyButton: 'کھیت کی حد بنائیں' },
    tooltips: {
      firstVertex: 'پہلا کونا لگانے کے لیے نقشے پر دبائیں',
      continueLine: 'اگلا کونا لگانے کے لیے دبائیں',
      finishPoly: 'ختم کرنے کے لیے پہلے کونے پر دبائیں',
    },
    actions: { finish: 'مکمل', removeLastVertex: 'آخری کونا ہٹائیں', cancel: 'منسوخ' },
  },
  roman_ur: {
    buttonTitles: { drawPolyButton: 'Khet ki had banayein' },
    tooltips: {
      firstVertex: 'Pehla kona lagane ke liye naqshay par dabayein',
      continueLine: 'Agla kona lagane ke liye dabayein',
      finishPoly: 'Khatam karne ke liye pehle konay par dabayein',
    },
    actions: { finish: 'Mukammal', removeLastVertex: 'Aakhri kona hatayein', cancel: 'Mansookh' },
  },
}
