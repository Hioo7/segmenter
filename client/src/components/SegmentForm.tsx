import React from 'react'
import SegmentService from '../services/SegmentService'

type Props = {
  service: SegmentService
  onResult: (r: { jobid?: string; zipUrl?: string; files?: string[] }) => void
}

type State = {
  file?: File
  min_area?: number
  classes?: string
  clip_threshold?: number
  loading: boolean
  error?: string
}

export default class SegmentForm extends React.Component<Props, State> {
  constructor(props: Props){
    super(props)
    this.state = { loading: false }
    this.onFileChange = this.onFileChange.bind(this)
    this.onSubmit = this.onSubmit.bind(this)
  }

  onFileChange(e: React.ChangeEvent<HTMLInputElement>){
    const file = e.target.files?.item(0) ?? undefined
    this.setState({ file })
  }
 
  async onSubmit(e: React.FormEvent){
    e.preventDefault()
    const { file, min_area, classes, clip_threshold } = this.state
    if (!file){
      this.setState({ error: 'Please choose a file to upload.' })
      return
    }

    this.setState({ loading: true, error: undefined })
    try {
      const { blob, jobid } = await this.props.service.segment(file, { min_area, classes, clip_threshold })
      // Create a blob URL for the zip
      const zipUrl = URL.createObjectURL(blob)

      // Try to fetch listing if jobid present
      let files: string[] | undefined = undefined
      if (jobid){
        try {
          files = await this.props.service.listFiles(jobid)
        } catch {
          // ignore listing errors
        }
      }

      this.props.onResult({ jobid, zipUrl, files })
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : String(err)
      this.setState({ error: message })
    } finally {
      this.setState({ loading: false })
    }
  }

  render(){
    const { loading, error } = this.state
    return (
      <section className="segment-form">
        <form onSubmit={this.onSubmit} className="grid grid-cols-1 gap-4">
          <div>
            <label className="block text-sm font-medium text-slate-700">Image (PNG/JPEG)</label>
            <input className="mt-1 block w-full text-sm text-slate-700 file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-indigo-50 file:text-indigo-700" type="file" accept="image/*" onChange={this.onFileChange} />
          </div>

          {/* <div className="grid sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-sm text-slate-600">Min area</label>
              <input className="mt-1 block w-full rounded-md border border-slate-200 px-3 py-2 text-sm" type="number" placeholder="pixels" onChange={(e) => this.setState({ min_area: e.target.value ? Number(e.target.value) : undefined })} />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-sm text-slate-600">Classes (comma-separated)</label>
              <input className="mt-1 block w-full rounded-md border border-slate-200 px-3 py-2 text-sm" type="text" placeholder="e.g. flower,leaf" onChange={(e) => this.setState({ classes: e.target.value || undefined })} />
            </div>
          </div>

          <div>
            <label className="block text-sm text-slate-600">CLIP threshold (0–1)</label>
            <input className="mt-1 block w-40 rounded-md border border-slate-200 px-3 py-2 text-sm" type="number" step="0.01" min="0" max="1" placeholder="0.25" onChange={(e) => this.setState({ clip_threshold: e.target.value ? Number(e.target.value) : undefined })} />
          </div> */}

          <div className="pt-2">
            <button type="submit" disabled={loading} className="inline-flex items-center px-4 py-2 bg-indigo-600 text-white rounded-md hover:bg-indigo-700 disabled:opacity-60">
              {loading ? 'Processing…' : 'Segment Image'}
            </button>
          </div>

          {error && <div className="text-sm text-red-600">{error}</div>}
        </form>
      </section>
    )
  }
}
