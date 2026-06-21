import { motion } from 'framer-motion'
import { Download, Layers, Scan, Zap } from 'lucide-react'

const features = [
  {
    icon: Scan,
    title: 'Smart Subject Detection',
    description:
      'Advanced AI identifies the main subject in your image with precision, ready for layer-based editing.',
  },
  {
    icon: Layers,
    title: 'Multi-Layer Architecture',
    description:
      'Separate subject and background into independent layers — built for future multi-object extraction.',
  },
  {
    icon: Zap,
    title: 'Instant Processing',
    description:
      'Powered by BRIA RMBG 2.0 via Hugging Face — professional background removal in seconds.',
  },
  {
    icon: Download,
    title: 'Flexible Export',
    description:
      'Download transparent PNGs, background images, or a complete ZIP package with metadata.',
  },
]

const container = {
  hidden: {},
  show: {
    transition: { staggerChildren: 0.12 },
  },
}

const item = {
  hidden: { opacity: 0, y: 24 },
  show: { opacity: 1, y: 0, transition: { duration: 0.5 } },
}

export default function Features() {
  return (
    <section id="features" className="py-24 sm:py-32">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center">
          <p className="text-sm font-semibold uppercase tracking-widest text-[#5BB1CD]">Features</p>
          <h2 className="mt-3 text-3xl font-bold tracking-tight text-white sm:text-4xl">
            Everything you need for layer extraction
          </h2>
          <p className="mt-4 text-lg text-white/60">
            A premium workflow from upload to export — designed for creators, designers, and developers.
          </p>
        </div>

        <motion.div
          variants={container}
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, margin: '-80px' }}
          className="mt-16 grid gap-6 sm:grid-cols-2 lg:grid-cols-4"
        >
          {features.map((feature) => (
            <motion.div
              key={feature.title}
              variants={item}
              whileHover={{ y: -6, transition: { duration: 0.2 } }}
              className="glass group rounded-2xl p-6 transition-shadow hover:shadow-xl hover:shadow-[#5BB1CD]/10"
            >
              <div className="mb-4 inline-flex rounded-xl bg-gradient-to-br from-[#5BB1CD]/20 to-[#87CEFA]/10 p-3">
                <feature.icon className="h-6 w-6 text-[#87CEFA]" />
              </div>
              <h3 className="text-lg font-semibold text-white">{feature.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-white/60">{feature.description}</p>
            </motion.div>
          ))}
        </motion.div>
      </div>
    </section>
  )
}
