'use client'

import { useEffect, useState } from 'react'
import { Header } from '@/components/Header'
import { Footer } from '@/components/Footer'
import { OwnerView } from '@/components/OwnerView'
import { OpsView } from '@/components/OpsView'
import { readInitialView, type ViewMode } from '@/components/ViewToggle'

export default function Dashboard() {
  const [view, setView] = useState<ViewMode>('owner')

  useEffect(() => {
    setView(readInitialView())
  }, [])

  return (
    <div className="min-h-screen flex flex-col bg-app">
      <Header view={view} onViewChange={setView} />
      <main className="flex-1">
        {view === 'owner' ? <OwnerView /> : <OpsView />}
      </main>
      <Footer />
    </div>
  )
}
