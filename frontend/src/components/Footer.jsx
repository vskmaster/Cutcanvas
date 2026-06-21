import { Link } from 'react-router-dom'

export default function Footer() {
  return (
    <footer className="border-t border-white/5 bg-[#0a0a0a] py-12">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col items-center justify-between gap-6 sm:flex-row">
          <Link to="/" className="flex items-center gap-2.5">
            <img
              src="/icon.png"
              alt="CutCanvas"
              className="h-8 w-8 rounded-lg object-cover"
            />
            <span className="font-semibold text-white">CutCanvas</span>
          </Link>

          <p className="text-sm text-white/50">
            Transform Images Into Editable AI Layers
          </p>

          <p className="text-sm text-white/40">
            © {new Date().getFullYear()} CutCanvas. All rights reserved.
          </p>
        </div>
      </div>
    </footer>
  )
}
