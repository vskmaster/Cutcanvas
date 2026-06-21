import { motion } from 'framer-motion'
import Navbar from '../components/Navbar'
import Hero from '../components/Hero'
import Features from '../components/Features'
import HowItWorks from '../components/HowItWorks'
import DemoPreview from '../components/DemoPreview'
import UploadSection from '../components/UploadSection'
import FAQ from '../components/FAQ'
import Footer from '../components/Footer'

export default function LandingPage() {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.3 }}
      className="min-h-screen bg-[#0D0D0D]"
    >
      <Navbar />
      <main>
        <Hero />
        <Features />
        <HowItWorks />
        <DemoPreview />
        <UploadSection />
        <FAQ />
      </main>
      <Footer />
    </motion.div>
  )
}
