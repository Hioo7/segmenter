import React from 'react'
import './App.css'
import SegmentForm from './components/SegmentForm'
import SegmentService from './services/SegmentService'
import SegmentResult from './components/SegmentResult'

type ResultState = {
  jobid?: string
  zipUrl?: string
  files?: string[]
}

export default class App extends React.Component<object, { result?: ResultState }>{
  private service: SegmentService

  constructor(props: object){
    super(props)
    this.state = { result: undefined }
    this.service = new SegmentService()
    this.onResult = this.onResult.bind(this)
  }

  onResult(result: ResultState){
    this.setState({ result })
  }

  render(){
    const { result } = this.state
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center p-6">
        <div className="w-full max-w-3xl bg-white rounded-2xl shadow-lg ring-1 ring-slate-200">
          <div className="p-8">
            <header className="mb-4">
              <h1 className="text-2xl font-semibold text-slate-900">Segmenter</h1>
              <p className="text-sm text-slate-600">Upload an image and download segmented outputs.</p>
            </header>

            <main className="space-y-6">
              <SegmentForm onResult={this.onResult} service={this.service} />
              {result && (
                <SegmentResult
                  jobid={result.jobid}
                  zipUrl={result.zipUrl}
                  files={result.files}
                  service={this.service}
                />
              )}
            </main>

          </div>
        </div>
      </div>
    )
  }
}
