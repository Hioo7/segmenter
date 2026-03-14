import { apiSegment, apiListFiles, apiDownloadFile } from '../config/constant'

class SegmentService {
  async segment(file: File, options?: { min_area?: number; classes?: string; clip_threshold?: number }){
    return apiSegment(file, options)
  }

  async listFiles(jobid: string){
    return apiListFiles(jobid)
  }

  async downloadFile(jobid: string, filename: string){
    return apiDownloadFile(jobid, filename)
  }
}

export default SegmentService
