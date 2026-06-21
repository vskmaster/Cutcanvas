import { useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  ArrowLeft,
  CheckCircle2,
  Download,
  Loader2,
  RefreshCw,
} from 'lucide-react'
import Navbar from '../components/Navbar'
import Footer from '../components/Footer'
import ResultCard from '../components/ResultCard'
import { getJob, removeBackground, resolveAssetUrl } from '../api/client'

export default function ResultsPage() {
  const { id } = useParams()
  const location = useLocation()
  const [result, setResult] = useState(location.state?.result || null)
  const [loading, setLoading] = useState(!location.state?.result)
  const [error, setError] = useState('')

  useEffect(() => {
    if (result) return

    let cancelled = false

    async function fetchResult() {
      try {
        setLoading(true)
        const data = await getJob(id)
        if (data.status !== 'completed') {
          const processed = await removeBackground(id)
          if (!cancelled) setResult(processed)
        } else if (!cancelled) {
          setResult(data)
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || 'Unable to load results.')
        }
      } finally {
        if (!cancelled) {
          setLoading(false)
        }
      }
    }

    fetchResult()
    return () => {
      cancelled = true
    }
  }, [id, result])

  const metadata = result?.metadata

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="min-h-screen bg-[#0D0D0D]"
    >
      <Navbar />

      <main className="mx-auto max-w-7xl px-4 pt-28 pb-20 sm:px-6 lg:px-8">
        <div className="mb-10 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <Link
              to="/#upload"
              className="mb-4 inline-flex items-center gap-2 text-sm text-white/60 transition hover:text-white"
            >
              <ArrowLeft className="h-4 w-4" />
              Back to upload
            </Link>
            <h1 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
              Your extracted layers
            </h1>
            <p className="mt-2 text-white/60">Job ID: {id}</p>
          </div>

          {result && (
            <motion.div
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              className="inline-flex items-center gap-2 rounded-full border border-[#5BB1CD]/30 bg-[#5BB1CD]/10 px-4 py-2 text-sm text-[#87CEFA]"
            >
              <CheckCircle2 className="h-4 w-4" />
              Completed...
            </motion.div>
          )}
        </div>

        {loading && (
          <div className="flex flex-col items-center justify-center py-24">
            <Loader2 className="h-10 w-10 animate-spin text-[#5BB1CD]" />
            <p className="mt-4 text-white/60">Loading results...</p>
          </div>
        )}

        {error && !loading && (
          <div className="glass mx-auto max-w-lg rounded-2xl p-8 text-center">
            <p className="text-red-300">{error}</p>
            <Link
              to="/#upload"
              className="mt-6 inline-flex items-center gap-2 rounded-full bg-white/10 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-white/15"
            >
              <RefreshCw className="h-4 w-4" />
              Try again
            </Link>
          </div>
        )}

        {result && !loading && (
          <>
            <div className="mb-8 flex flex-wrap gap-3">
              <a
                href={resolveAssetUrl(result.zip_url)}
                download={`cutcanvas-${id}.zip`}
                className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-[#5BB1CD] to-[#87CEFA] px-6 py-3 text-sm font-semibold text-[#0D0D0D] transition hover:opacity-90"
              >
                <Download className="h-4 w-4" />
                Download ZIP Package
              </a>
            </div>

            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
              <ResultCard
                title="Original Image"
                imageUrl={result.original_url}
                width={metadata?.original?.width}
                height={metadata?.original?.height}
                sizeBytes={metadata?.original?.size_bytes}
                downloadUrl={result.original_url}
                downloadName={`original-${id}.png`}
              />
              <ResultCard
                title="Subject PNG"
                imageUrl={result.subject_url}
                width={metadata?.subject?.width}
                height={metadata?.subject?.height}
                sizeBytes={metadata?.subject?.size_bytes}
                downloadUrl={result.subject_url}
                downloadName="subject.png"
                checkerboard
              />
              <ResultCard
                title="Background"
                imageUrl={result.background_url}
                width={metadata?.background?.width}
                height={metadata?.background?.height}
                sizeBytes={metadata?.background?.size_bytes}
                downloadUrl={result.background_url}
                downloadName="background.png"
              />
            </div>
          </>
        )}
      </main>

      <Footer />
    </motion.div>
  )
}
