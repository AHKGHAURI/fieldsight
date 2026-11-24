import { useState } from 'react'

// Full-screen background for the login page.
// 1) To use a real aerial photo: put it at  public/farm.jpg  and set USE_FARM_PHOTO = true
//    (off by default, so the page never requests a missing file and logs a 404).
// 2) Otherwise a drawn aerial farmland scene (below) is shown, so the page never looks empty.

const USE_FARM_PHOTO = false

const COLS = 4
const ROWS = 5
const STEP = 200
const jit = (i, j, k) => Math.round(Math.sin(i * 12.9898 + j * 78.233 + k * 37.719) * 24)
const vertex = (i, j) => [i * STEP - 20 + (i > 0 && i < COLS ? jit(i, j, 1) : 0), j * STEP - 20 + (j > 0 && j < ROWS ? jit(i, j, 2) : 0)]

const CROPS = ['#4f9a4d', '#79b95a', '#3f8a47', '#a3c964', '#c3b872', '#5aa653', '#86bd5e', '#cdbd86', '#46934b', '#6fb058',
  '#a9cc6c', '#3b8444', '#bdb774', '#62a954', '#4a9549', '#8cc060', '#c9bb80', '#58a152', '#77b65d', '#a0c86a']
const PATTERN = ['a', 'b', 'c', 'b', 'c', 'a', 'a', 'c', 'b', 'a', 'b', 'c', 'a', 'b', 'a', 'c', 'a', 'c', 'b', 'a']

const plots = Array.from({ length: COLS * ROWS }, (_, n) => {
  const i = n % COLS
  const j = Math.floor(n / COLS)
  const pts = [vertex(i, j), vertex(i + 1, j), vertex(i + 1, j + 1), vertex(i, j + 1)]
  return { n, d: pts.map((p) => p.join(',')).join(' '), fill: CROPS[n % CROPS.length], pattern: PATTERN[n % PATTERN.length] }
})

export default function AuthArt() {
  const [photo, setPhoto] = useState(USE_FARM_PHOTO)
  return (
    <div className="auth-bg" aria-hidden="true">
      <svg viewBox="0 0 800 1000" preserveAspectRatio="xMidYMid slice" focusable="false">
        <defs>
          <pattern id="rows-a" width="9" height="9" patternUnits="userSpaceOnUse"><path d="M0 4.5H9" stroke="#0d2f1e" strokeOpacity=".15" strokeWidth="2.2" /></pattern>
          <pattern id="rows-b" width="9" height="9" patternUnits="userSpaceOnUse"><path d="M4.5 0V9" stroke="#0d2f1e" strokeOpacity=".15" strokeWidth="2.2" /></pattern>
          <pattern id="rows-c" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(28)"><path d="M0 5H10" stroke="#0d2f1e" strokeOpacity=".15" strokeWidth="2.2" /></pattern>
        </defs>
        <rect width="800" height="1000" fill="#5b5638" />
        {plots.map((p) => (
          <g key={p.n}>
            <polygon points={p.d} fill={p.fill} stroke="#5b5638" strokeWidth="7" strokeLinejoin="round" />
            <polygon points={p.d} fill={`url(#rows-${p.pattern})`} />
          </g>
        ))}
        <path d="M-20 330C200 300 360 360 560 330S760 290 840 310" fill="none" stroke="#d8c898" strokeWidth="11" strokeLinecap="round" opacity=".9" />
        <path d="M840 -20C650 190 560 310 440 430S160 690 -30 790" fill="none" stroke="#1f5f80" strokeWidth="44" />
        <path d="M840 -20C650 190 560 310 440 430S160 690 -30 790" fill="none" stroke="#3d8fb8" strokeWidth="30" />
        <path d="M840 -20C650 190 560 310 440 430S160 690 -30 790" fill="none" stroke="#9bd4e6" strokeWidth="6" strokeOpacity=".7" strokeDasharray="2 22" strokeLinecap="round" />
        {[[540, 262, 15], [560, 280, 11], [300, 560, 14], [322, 578, 10], [120, 700, 13], [650, 160, 12]].map(([x, y, r]) => (
          <g key={`${x}-${y}`}><circle cx={x + 5} cy={y + 6} r={r} fill="#0d2f1e" opacity=".35" /><circle cx={x} cy={y} r={r} fill="#1f5a33" /></g>
        ))}
      </svg>
      {photo && <img className="auth-photo" src="/farm.jpg" alt="" onError={() => setPhoto(false)} />}
      <div className="auth-tint" />
    </div>
  )
}
