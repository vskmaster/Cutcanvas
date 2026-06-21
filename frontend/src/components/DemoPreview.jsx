import { motion } from 'framer-motion'
import { CheckCircle2 } from 'lucide-react'

const demoLayers = [
  {
    label: 'Original',
    caption: 'Source image',
    src: '/demo/demo-original.jpg',
    alt: 'Original product photo with sneaker on gradient background',
    checker: false,
  },
  {
    label: 'Subject PNG',
    caption: 'Transparent layer',
    src: '/demo/demo-subject.png',
    alt: 'Extracted sneaker subject with transparent background',
    checker: true,
  },
  {
    label: 'Background',
    caption: 'Isolated backdrop',
    src: '/demo/demo-background.jpg',
    alt: 'Generated background layer without the subject',
    checker: false,
  },
]

export default function DemoPreview() {
  return (
    <section id="demo" className="py-24 sm:py-32">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid items-center gap-12 lg:grid-cols-2">
          <div>
            <p className="text-sm font-semibold uppercase tracking-widest text-[#5BB1CD]">Demo Preview</p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight text-white sm:text-4xl">
              See the layers come to life
            </h2>
            <p className="mt-4 text-lg text-white/60">
              CutCanvas separates your image into clean, editable layers — perfect for design tools,
              presentations, and creative workflows.
            </p>

            <ul className="mt-8 space-y-4">
              {[
                'Transparent subject PNG with clean edges',
                'Generated background layer for compositing',
                'Export-ready ZIP with metadata included',
              ].map((point) => (
                <li key={point} className="flex items-start gap-3 text-white/70">
                  <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#87CEFA]" />
                  {point}
                </li>
              ))}
            </ul>
          </div>

          <motion.div
            initial={{ opacity: 0, scale: 0.96 }}
            whileInView={{ opacity: 1, scale: 1 }}
            viewport={{ once: true }}
            transition={{ duration: 0.6 }}
            className="glass rounded-3xl p-6"
          >
            <div className="grid gap-4 sm:grid-cols-3">
              {demoLayers.map((layer, index) => (
                <motion.div
                  key={layer.label}
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ delay: index * 0.15 }}
                  whileHover={{ scale: 1.03 }}
                  className="rounded-2xl border border-white/10 bg-black/20 p-3"
                >
                  <div
                    className={`relative aspect-square overflow-hidden rounded-xl border border-white/5 ${layer.checker ? 'checkerboard' : 'bg-[#101828]'}`}
                  >
                    <img
                      src={layer.src}
                      alt={layer.alt}
                      className="h-full w-full object-contain p-2"
                      loading="lazy"
                    />
                  </div>
                  <p className="mt-3 text-sm font-medium text-white">{layer.label}</p>
                  <p className="text-xs text-white/50">{layer.caption}</p>
                </motion.div>
              ))}
            </div>
          </motion.div>
        </div>
      </div>
    </section>
  )
}
