import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { ChevronDown } from 'lucide-react'

const faqs = [
  {
    question: 'What image formats are supported?',
    answer:
      'CutCanvas supports PNG, JPG, JPEG, and WEBP files up to 10MB. For best results, use high-quality images with clear subject separation.',
  },
  {
    question: 'What AI model powers background removal?',
    answer:
      'We use BRIA RMBG 2.0 through the Hugging Face Inference API — a state-of-the-art model for professional background removal.',
  },
  {
    question: 'What is included in the ZIP download?',
    answer:
      'The ZIP package contains subject.png (transparent foreground), background.png (isolated background), and metadata.json with image dimensions and processing details.',
  },
  {
    question: 'Is my data stored permanently?',
    answer:
      'Uploaded images and generated outputs are stored locally on the server filesystem for download access. You can deploy with your own retention policies.',
  },
  {
    question: 'Can I use CutCanvas commercially?',
    answer:
      'BRIA RMBG 2.0 is available for non-commercial use via Hugging Face. Commercial use requires a license from BRIA AI. Review their model card for details.',
  },
]

export default function FAQ() {
  const [openIndex, setOpenIndex] = useState(0)

  return (
    <section id="faq" className="py-24 sm:py-32">
      <div className="mx-auto max-w-3xl px-4 sm:px-6 lg:px-8">
        <div className="text-center">
          <p className="text-sm font-semibold uppercase tracking-widest text-[#5BB1CD]">FAQ</p>
          <h2 className="mt-3 text-3xl font-bold tracking-tight text-white sm:text-4xl">
            Frequently asked questions
          </h2>
        </div>

        <div className="mt-12 space-y-3">
          {faqs.map((faq, index) => {
            const isOpen = openIndex === index
            return (
              <div key={faq.question} className="glass overflow-hidden rounded-2xl">
                <button
                  type="button"
                  onClick={() => setOpenIndex(isOpen ? -1 : index)}
                  className="flex w-full items-center justify-between px-6 py-4 text-left"
                >
                  <span className="font-medium text-white">{faq.question}</span>
                  <ChevronDown
                    className={`h-5 w-5 shrink-0 text-white/50 transition-transform ${isOpen ? 'rotate-180' : ''}`}
                  />
                </button>
                <AnimatePresence initial={false}>
                  {isOpen && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: 'auto', opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      transition={{ duration: 0.25 }}
                    >
                      <p className="px-6 pb-4 text-sm leading-relaxed text-white/60">{faq.answer}</p>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            )
          })}
        </div>
      </div>
    </section>
  )
}
