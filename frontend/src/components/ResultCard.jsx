import { motion } from 'framer-motion'
import { Download } from 'lucide-react'
import { resolveAssetUrl } from '../api/client'

function formatBytes(bytes) {
  if (!bytes) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function ResultCard({ title, imageUrl, width, height, sizeBytes, downloadUrl, downloadName, checkerboard = false }) {
  const resolvedUrl = resolveAssetUrl(imageUrl)

  return (
    <motion.div
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ y: -4 }}
      transition={{ duration: 0.4 }}
      className="glass flex flex-col overflow-hidden rounded-2xl"
    >
      <div className="border-b border-white/5 px-5 py-4">
        <h3 className="font-semibold text-white">{title}</h3>
        <p className="mt-1 text-xs text-white/50">
          {width && height ? `${width} × ${height}px` : '—'} · {formatBytes(sizeBytes)}
        </p>
      </div>

      <div className={`relative aspect-square ${checkerboard ? 'checkerboard' : 'bg-[#101828]'}`}>
        {resolvedUrl && (
          <img
            src={resolvedUrl}
            alt={title}
            className="h-full w-full object-contain p-4"
          />
        )}
      </div>

      <div className="p-5">
        <a
          href={resolveAssetUrl(downloadUrl)}
          download={downloadName}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#5BB1CD] to-[#87CEFA] px-4 py-2.5 text-sm font-semibold text-[#0D0D0D] transition hover:opacity-90"
        >
          <Download className="h-4 w-4" />
          Download
        </a>
      </div>
    </motion.div>
  )
}
