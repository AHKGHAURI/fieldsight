/** Method, assumptions, limits and credits (build guide sections 10.1 and 11.1). English for judges/officers. */
export default function About({ onBack }) {
  return (
    <article className="about">
      <button className="btn" onClick={onBack}>← Back</button>
      <h2>How Fasal Nigehbaan works</h2>
      <ol>
        <li><strong>Satellite:</strong> free Sentinel-2 images (10 m pixels, about every 5 days). Clouds,
          shadows and water are masked; crop health (NDVI) is computed for every clear image of your field.
          Sudden dips that recover are treated as haze.</li>
        <li><strong>Zones:</strong> the latest clear image shows which parts of the field are weaker or stronger.</li>
        <li><strong>Water:</strong> a soil-water balance (FAO-56): crop water use = crop factor × reference
          evapotranspiration (Open-Meteo), minus useful rain, plus your irrigations. When the water missing from
          the root zone reaches the readily available amount, it is time to irrigate.</li>
        <li><strong>Rules</strong> turn these into a green / yellow / red status with a confidence level.</li>
        <li><strong>Wording:</strong> an AI model only rephrases the computed result in simple Urdu; every number
          is checked, and hand-written text is used if the check fails.</li>
      </ol>
      <h3>Limits</h3>
      <ul>
        <li>Satellites see crop vigour, not soil moisture. Irrigation timing is a model estimate: confirm in the field.</li>
        <li>Small fields (under about 2 acres) have few pixels. Clouds and winter fog cause gaps.</li>
        <li>Crop factors and soil water capacity are textbook (FAO-56) values, not yet calibrated locally.</li>
        <li>The app only knows about irrigation you report with “I irrigated”.</li>
        <li>This is decision support, not a replacement for local agronomy advice.</li>
      </ul>
      <h3>Data and credits</h3>
      <ul>
        <li>Sentinel-2 imagery: Copernicus / ESA, via Element 84 Earth Search (AWS Open Data)</li>
        <li>Weather and evapotranspiration: Open-Meteo (CC BY 4.0)</li>
        <li>Basemap: Esri World Imagery</li>
        <li>Crop coefficients: FAO Irrigation and Drainage Paper 56</li>
        <li>Wording: Google Gemini (Groq as backup)</li>
        <li>Software: FastAPI, rasterio, pystac-client, React, Leaflet, Leaflet-Geoman, Recharts</li>
      </ul>
    </article>
  )
}
