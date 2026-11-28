import { useEffect, useState } from 'react'
import { apiImageUrl } from './http'

/**
 * A backend image (e.g. the NDVI map overlay) as a local blob: URL, loaded with apiFetch so tunnels that show a
 * browser warning page (ngrok free) still return the image. null while loading, on error, or when path is null.
 */
export function useApiImage(path) {
  const [loaded, setLoaded] = useState({ path: null, url: null })
  useEffect(() => {
    if (!path) return undefined
    const ctrl = new AbortController()
    let url = null
    apiImageUrl(path, { signal: ctrl.signal })
      .then((u) => { url = u; setLoaded({ path, url: u }) })
      .catch(() => { /* no overlay: the map still shows the field outline */ })
    return () => { ctrl.abort(); if (url) URL.revokeObjectURL(url) }
  }, [path])
  return loaded.path === path ? loaded.url : null
}
