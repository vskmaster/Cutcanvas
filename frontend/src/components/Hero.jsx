import { motion } from 'framer-motion'
import { ArrowRight, Play, Sparkles } from 'lucide-react'

export default function Hero() {
  return (
    <section className="relative overflow-hidden pt-32 pb-20 sm:pt-40 sm:pb-28">
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute top-20 left-1/2 h-[520px] w-[520px] -translate-x-1/2 rounded-full bg-[#5BB1CD]/10 blur-[120px]" />
        <div className="absolute top-40 right-0 h-[320px] w-[320px] rounded-full bg-[#87CEFA]/10 blur-[100px]" />
      </div>

      <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="mx-auto max-w-4xl text-center"
        >
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-4 py-1.5 text-sm text-white/80">
            <Sparkles className="h-4 w-4 text-[#87CEFA]" />
            AI-Powered Layer Extraction
          </div>

          <h1 className="text-4xl font-bold tracking-tight sm:text-6xl lg:text-7xl">
            <span className="gradient-text">Transform Images Into</span>
            <br />
            <span className="text-white">Editable AI Layers</span>
          </h1>

          <p className="mx-auto mt-6 max-w-2xl text-lg text-white/60 sm:text-xl">
            Upload any image and instantly extract subjects, backgrounds, and visual elements using AI.
          </p>

          <div className="mt-10 flex flex-col items-center justify-center gap-4 sm:flex-row">
            <a
              href="#upload"
              className="group inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-[#5BB1CD] to-[#87CEFA] px-8 py-3.5 text-base font-semibold text-[#0D0D0D] shadow-lg shadow-[#5BB1CD]/25 transition hover:scale-[1.02]"
            >
              Upload Image
              <ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" />
            </a>
            <a
              href="#demo"
              className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-8 py-3.5 text-base font-semibold text-white transition hover:bg-white/10"
            >
              <Play className="h-4 w-4" />
              View Demo
            </a>
          </div>
        </motion.div>
      </div>
    </section>
  )
}
