import React from 'react'
import SegmentService from '../services/SegmentService'

type Props = {
  jobid?: string
  zipUrl?: string
  files?: string[]
  service: SegmentService
}

type State = {
  downloading?: string
}

export default class SegmentResult extends React.Component<Props, State> {
  constructor(props: Props){
    super(props)
    this.state = {}
    this.downloadFile = this.downloadFile.bind(this)
  }

  async downloadFile(filename: string){
    const { jobid, service } = this.props
    if (!jobid) return
    this.setState({ downloading: filename })
    try {
      const blob = await service.downloadFile(jobid, filename)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = filename
      document.body.appendChild(a)
      a.click()
      a.remove()
      URL.revokeObjectURL(url)
    } catch (err) {
      console.error('download failed', err)
    } finally {
      this.setState({ downloading: undefined })
    }
  }

  render(){
    const { jobid, zipUrl, files } = this.props
    const { downloading } = this.state
    return (
      <section className="segment-result bg-white rounded-md p-4 shadow-sm">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-medium text-slate-900">Result</h2>
          {jobid && <div className="text-xs text-slate-500">Job: <span className="font-mono">{jobid}</span></div>}
        </div>

        <div className="mt-3">
          {zipUrl && (
            <a className="inline-flex items-center px-3 py-2 bg-emerald-600 text-white rounded-md hover:bg-emerald-700" href={zipUrl} download={`segments.zip`}>Download ZIP</a>
          )}
        </div>

        {files && files.length > 0 && (
          <div className="file-list mt-4">
            <h3 className="text-sm text-slate-700 mb-2">Files</h3>
            <ul className="space-y-2">
              {files.map((f) => (
                <li key={f} className="flex items-center justify-between gap-3">
                  <span className="text-sm text-slate-800">{f}</span>
                  <button className="inline-flex items-center px-3 py-1.5 bg-indigo-600 text-white rounded-md text-sm hover:bg-indigo-700 disabled:opacity-60" onClick={() => this.downloadFile(f)} disabled={downloading === f}>
                    {downloading === f ? 'Downloading…' : 'Download'}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>
    )
  }
}
