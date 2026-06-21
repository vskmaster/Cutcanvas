const API_URL = import.meta.env.VITE_API_URL || '/api'

async function parseError(response) {
  try {
    const data = await response.json()
    return data.detail || data.message || data.error || 'Request failed.'
  } catch {
    return `Request failed with status ${response.status}.`
  }
}

export async function uploadImage(file) {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`${API_URL}/upload`, {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    throw new Error(await parseError(response))
  }

  return response.json()
}

export async function removeBackground(jobId) {
  const response = await fetch(`${API_URL}/remove-background`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ id: jobId }),
  })

  if (!response.ok) {
    throw new Error(await parseError(response))
  }

  return response.json()
}

export function resolveAssetUrl(url) {
  if (!url) return ''
  if (url.startsWith('http')) return url
  if (url.startsWith('/api')) return url
  if (url.startsWith('/')) return `${API_URL}${url}`
  return `${API_URL}/${url}`
}

export function getDownloadHref(url, filename) {
  const resolved = resolveAssetUrl(url)
  if (!filename) return resolved
  return `${resolved}${resolved.includes('?') ? '&' : '?'}download=${encodeURIComponent(filename)}`
}

export async function getJob(jobId) {
  const response = await fetch(`${API_URL}/jobs/${jobId}`)

  if (!response.ok) {
    throw new Error(await parseError(response))
  }

  return response.json()
}

export async function checkApiHealth() {
  const response = await fetch(`${API_URL}/`)
  if (!response.ok) {
    throw new Error('API is unavailable.')
  }
  return response.json()
}
