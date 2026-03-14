export const BASE_API = (import.meta.env.VITE_API_URL as string) || 'http://localhost:8000'

export const ENDPOINTS = {
  SEGMENT: '/segment',
  JOB_FILES: (jobid: string) => `/jobs/${encodeURIComponent(jobid)}/files`,
  JOB_FILE: (jobid: string, filename: string) => `/jobs/${encodeURIComponent(jobid)}/file/${encodeURIComponent(filename)}`,
  JOB_ZIP: (jobid: string) => `/jobs/${encodeURIComponent(jobid)}/download`,
}

function buildUrl(path: string, params?: Record<string, string | number | undefined>){
  const url = new URL(path, BASE_API)
  if (params){
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && String(v).length > 0){
        url.searchParams.append(k, String(v))
      }
    })
  }
  return url.toString()
}

export type SegmentOptions = { min_area?: number; classes?: string; clip_threshold?: number }

export async function apiSegment(file: File, options?: SegmentOptions){
  const fd = new FormData()
  fd.append('file', file)

  const url = buildUrl(ENDPOINTS.SEGMENT, {
    min_area: options?.min_area,
    classes: options?.classes,
    clip_threshold: options?.clip_threshold,
  })

  const resp = await fetch(url, { method: 'POST', body: fd })
  if (!resp.ok){
    const text = await resp.text().catch(() => '')
    throw new Error(`Upload failed: ${resp.status} ${resp.statusText} ${text}`)
  }

  const blob = await resp.blob()
  const jobid = resp.headers.get('X-Job-Id') || undefined
  return { blob, jobid }
}

export async function apiListFiles(jobid: string){
  const url = new URL(ENDPOINTS.JOB_FILES(jobid), BASE_API).toString()
  const resp = await fetch(url)
  if (!resp.ok) throw new Error(`Failed to list files: ${resp.status}`)
  const body = await resp.json()
  return body.files as string[]
}

export async function apiDownloadFile(jobid: string, filename: string){
  const url = new URL(ENDPOINTS.JOB_FILE(jobid, filename), BASE_API).toString()
  const resp = await fetch(url)
  if (!resp.ok) throw new Error(`Failed to download file: ${resp.status}`)
  const blob = await resp.blob()
  return blob
}

export default {
  BASE_API,
  ENDPOINTS,
  apiSegment,
  apiListFiles,
  apiDownloadFile,
}
