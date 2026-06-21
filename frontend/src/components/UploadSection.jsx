import { useCallback, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import {
  AlertCircle,
  FileImage,
  Loader2,
  Upload,
  X,
} from 'lucide-react'
import { removeBackground, uploadImage } from '../api/client'

const ALLOWED_TYPES = ['image/png', 'image/jpeg', 'image/jpg', 'image/webp']
const ALLOWED_EXTENSIONS = ['.png', '.jpg', '.jpeg', '.webp']
const MAX_SIZE_MB = 10

const PROCESS_STEPS = [
  'Uploading...',
  'Analyzing...',
  'Removing Background...',
  'Generating Output...',
  'Completed...',
]

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function UploadSection() {
  const navigate = useNavigate()
  const inputRef = useRef(null)
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [dragging, setDragging] = useState(false)
  const [processing, setProcessing] = useState(false)
  const [stepIndex, setStepIndex] = useState(0)
  const [error, setError] = useState('')

  const validateFile = useCallback((selected) => {
    const extension = selected.name.slice(selected.name.lastIndexOf('.')).toLowerCase()
    if (!ALLOWED_TYPES.includes(selected.type) && !ALLOWED_EXTENSIONS.includes(extension)) {
      return 'Invalid file type. Please upload PNG, JPG, JPEG, or WEBP.'
    }
    if (selected.size > MAX_SIZE_MB * 1024 * 1024) {
      return `File too large. Maximum size is ${MAX_SIZE_MB}MB.`
    }
    return null
  }, [])

  const handleFile = useCallback(
    (selected) => {
      setError('')
      const validationError = validateFile(selected)
      if (validationError) {
        setError(validationError)
        return
      }

      setFile(selected)
      const reader = new FileReader()
      reader.onload = (event) => setPreview(event.target.result)
      reader.readAsDataURL(selected)
    },
    [validateFile],
  )

  const onDrop = useCallback(
    (event) => {
      event.preventDefault()
      setDragging(false)
      const dropped = event.dataTransfer.files?.[0]
      if (dropped) handleFile(dropped)
    },
    [handleFile],
  )

  const clearFile = () => {
    setFile(null)
    setPreview(null)
    setError('')
    if (inputRef.current) inputRef.current.value = ''
  }

  const processImage = async () => {
    if (!file || processing) return

    setProcessing(true)
    setStepIndex(0)
    setError('')

    try {
      setStepIndex(0)
      const uploadResult = await uploadImage(file)

      setStepIndex(1)
      await new Promise((resolve) => setTimeout(resolve, 400))

      setStepIndex(2)
      const result = await removeBackground(uploadResult.id)

      setStepIndex(3)
      await new Promise((resolve) => setTimeout(resolve, 400))

      setStepIndex(4)
      await new Promise((resolve) => setTimeout(resolve, 600))

      navigate(`/results/${result.id}`, { state: { result } })
    } catch (err) {
      setError(err.message || 'Processing failed. Please try again.')
      setProcessing(false)
      setStepIndex(0)
    }
  }

  return (
    <section id="upload" className="border-t border-white/5 bg-[#0a0a0a] py-24 sm:py-32">
      <div className="mx-auto max-w-4xl px-4 sm:px-6 lg:px-8">
        <div className="text-center">
          <p className="text-sm font-semibold uppercase tracking-widest text-[#87CEFA]">Upload</p>
          <h2 className="mt-3 text-3xl font-bold tracking-tight text-white sm:text-4xl">
            Extract layers from your image
          </h2>
          <p className="mt-4 text-lg text-white/60">
            Drag and drop or choose a file to begin AI-powered background removal.
          </p>
        </div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="mt-12"
        >
          <div
            onDragOver={(event) => {
              event.preventDefault()
              setDragging(true)
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            className={`glass relative overflow-hidden rounded-3xl p-8 transition ${
              dragging ? 'border-[#5BB1CD]/50 bg-[#5BB1CD]/5' : ''
            }`}
          >
            <input
              ref={inputRef}
              type="file"
              accept=".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp"
              className="hidden"
              onChange={(event) => {
                const selected = event.target.files?.[0]
                if (selected) handleFile(selected)
              }}
            />

            {!file ? (
              <button
                type="button"
                onClick={() => inputRef.current?.click()}
                className="flex w-full flex-col items-center justify-center rounded-2xl border-2 border-dashed border-white/10 py-16 transition hover:border-[#5BB1CD]/40 hover:bg-white/[0.02]"
              >
                <div className="mb-4 rounded-2xl bg-gradient-to-br from-[#5BB1CD]/20 to-[#87CEFA]/10 p-4">
                  <Upload className="h-8 w-8 text-[#87CEFA]" />
                </div>
                <p className="text-lg font-medium text-white">Drag & drop your image here</p>
                <p className="mt-2 text-sm text-white/50">or click to browse — PNG, JPG, JPEG, WEBP up to {MAX_SIZE_MB}MB</p>
              </button>
            ) : (
              <div className="grid gap-6 md:grid-cols-[200px_1fr]">
                <div className="relative overflow-hidden rounded-2xl border border-white/10">
                  <img src={preview} alt="Preview" className="aspect-square w-full object-cover" />
                  {!processing && (
                    <button
                      type="button"
                      onClick={clearFile}
                      className="absolute top-2 right-2 rounded-full bg-black/60 p-1.5 text-white/80 transition hover:bg-black/80"
                      aria-label="Remove file"
                    >
                      <X className="h-4 w-4" />
                    </button>
                  )}
                </div>

                <div className="flex flex-col justify-center">
                  <div className="flex items-start gap-3">
                    <FileImage className="mt-1 h-5 w-5 text-[#87CEFA]" />
                    <div>
                      <p className="font-medium text-white">{file.name}</p>
                      <p className="text-sm text-white/50">{formatBytes(file.size)}</p>
                    </div>
                  </div>

                  <AnimatePresence mode="wait">
                    {processing ? (
                      <motion.div
                        key="processing"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="mt-6"
                      >
                        <div className="flex items-center gap-3">
                          <Loader2 className="h-5 w-5 animate-spin text-[#5BB1CD]" />
                          <p className="text-sm font-medium text-[#87CEFA]">{PROCESS_STEPS[stepIndex]}</p>
                        </div>
                        <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-white/10">
                          <motion.div
                            className="h-full rounded-full bg-gradient-to-r from-[#5BB1CD] to-[#87CEFA]"
                            initial={{ width: '0%' }}
                            animate={{ width: `${((stepIndex + 1) / PROCESS_STEPS.length) * 100}%` }}
                            transition={{ duration: 0.4 }}
                          />
                        </div>
                      </motion.div>
                    ) : (
                      <motion.div
                        key="actions"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="mt-6 flex flex-wrap gap-3"
                      >
                        <button
                          type="button"
                          onClick={processImage}
                          className="rounded-full bg-gradient-to-r from-[#5BB1CD] to-[#87CEFA] px-6 py-2.5 text-sm font-semibold text-[#0D0D0D] transition hover:opacity-90"
                        >
                          Extract Layers
                        </button>
                        <button
                          type="button"
                          onClick={() => inputRef.current?.click()}
                          className="rounded-full border border-white/10 px-6 py-2.5 text-sm font-medium text-white/80 transition hover:bg-white/5"
                        >
                          Change File
                        </button>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              </div>
            )}
          </div>

          <AnimatePresence>
            {error && (
              <motion.div
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="mt-4 flex items-start gap-3 rounded-2xl border border-red-500/20 bg-red-500/10 px-4 py-3 text-sm text-red-200"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                {error}
              </motion.div>
            )}
          </AnimatePresence>
        </motion.div>
      </div>
    </section>
  )
}
