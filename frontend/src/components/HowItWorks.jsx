import { motion } from 'framer-motion'

const steps = [
  {
    step: '01',
    title: 'Upload Your Image',
    description: 'Drag and drop or pick a PNG, JPG, JPEG, or WEBP file.',
    colors: ['#5BB1CD', '#87CEFA'],
    illustration: (
      <svg viewBox="0 0 200 160" className="h-full w-full" fill="none">
        <rect x="40" y="30" width="120" height="90" rx="12" fill="#101828" stroke="#5BB1CD" strokeWidth="2" />
        <path d="M70 95 L90 70 L105 85 L130 55" stroke="#87CEFA" strokeWidth="3" strokeLinecap="round" />
        <circle cx="85" cy="55" r="8" fill="#5BB1CD" />
        <path d="M100 120 L100 145 M85 130 L100 145 L115 130" stroke="#87CEFA" strokeWidth="3" strokeLinecap="round" />
      </svg>
    ),
  },
  {
    step: '02',
    title: 'AI Analyses & Segments',
    description: 'BRIA RMBG 2.0 detects and segments the main subject automatically.',
    colors: ['#87CEFA', '#5BB1CD'],
    illustration: (
      <svg viewBox="0 0 200 160" className="h-full w-full" fill="none">
        <rect x="35" y="35" width="130" height="90" rx="12" fill="#101828" stroke="#87CEFA" strokeWidth="2" />
        <circle cx="100" cy="80" r="28" stroke="#5BB1CD" strokeWidth="2" strokeDasharray="6 4" />
        <path d="M72 80 Q100 45 128 80 Q100 115 72 80" fill="#5BB1CD" fillOpacity="0.3" stroke="#87CEFA" strokeWidth="2" />
        <circle cx="145" cy="45" r="6" fill="#87CEFA" />
        <circle cx="155" cy="55" r="4" fill="#5BB1CD" />
      </svg>
    ),
  },
  {
    step: '03',
    title: 'Inspect Your Layers',
    description: 'Preview the original, subject PNG, and generated background side by side.',
    colors: ['#5BB1CD', '#101828'],
    illustration: (
      <svg viewBox="0 0 200 160" className="h-full w-full" fill="none">
        <rect x="25" y="45" width="45" height="55" rx="8" fill="#181818" stroke="#5BB1CD" strokeWidth="1.5" />
        <rect x="78" y="35" width="45" height="55" rx="8" fill="#101828" stroke="#87CEFA" strokeWidth="2" />
        <rect x="131" y="45" width="45" height="55" rx="8" fill="#181818" stroke="#5BB1CD" strokeWidth="1.5" />
        <path d="M88 55 L98 70 L113 50" stroke="#87CEFA" strokeWidth="2" strokeLinecap="round" />
        <rect x="88" y="72" width="24" height="8" rx="2" fill="#5BB1CD" fillOpacity="0.4" />
      </svg>
    ),
  },
  {
    step: '04',
    title: 'Export as ZIP',
    description: 'Download individual layers or a ZIP with subject, background, and metadata.',
    colors: ['#87CEFA', '#5BB1CD'],
    illustration: (
      <svg viewBox="0 0 200 160" className="h-full w-full" fill="none">
        <rect x="55" y="25" width="90" height="110" rx="10" fill="#101828" stroke="#87CEFA" strokeWidth="2" />
        <rect x="70" y="50" width="60" height="12" rx="3" fill="#5BB1CD" fillOpacity="0.5" />
        <rect x="70" y="70" width="60" height="12" rx="3" fill="#87CEFA" fillOpacity="0.4" />
        <rect x="70" y="90" width="60" height="12" rx="3" fill="#5BB1CD" fillOpacity="0.3" />
        <path d="M100 115 L100 140 M85 125 L100 140 L115 125" stroke="#87CEFA" strokeWidth="3" strokeLinecap="round" />
      </svg>
    ),
  },
]

export default function HowItWorks() {
  return (
    <section id="how-it-works" className="border-y border-white/5 bg-[#0a0a0a] py-24 sm:py-32">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center">
          <p className="text-sm font-semibold uppercase tracking-widest text-[#87CEFA]">How It Works</p>
          <h2 className="mt-3 text-3xl font-bold tracking-tight text-white sm:text-4xl">
            Four steps to editable layers
          </h2>
        </div>

        <div className="mt-16 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
          {steps.map((step, index) => (
            <motion.div
              key={step.step}
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: index * 0.1, duration: 0.5 }}
              whileHover={{ y: -8 }}
              className="glass flex flex-col rounded-2xl p-6"
            >
              <div className="mb-4 flex h-36 items-center justify-center rounded-xl bg-gradient-to-br from-[#101828] to-[#181818] p-4">
                {step.illustration}
              </div>
              <span className="text-xs font-bold tracking-widest text-[#5BB1CD]">STEP {step.step}</span>
              <h3 className="mt-2 text-lg font-semibold text-white">{step.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-white/60">{step.description}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  )
}
