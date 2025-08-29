import React from 'react'
import { Outlet } from 'react-router-dom'
import Header from './Header'
import Sidebar from './Sidebar'

export default function Layout() {
  return (
    <div className="min-h-screen w-full bg-slate-50 dark:bg-zinc-950 text-slate-900 dark:text-slate-100">
      <Header />
      
      <main className="mx-auto max-w-7xl px-3 py-6 grid grid-cols-12 gap-6">
        <Sidebar />
        <section className="col-span-12 md:col-span-9 lg:col-span-10">
          <Outlet />
        </section>
      </main>
    </div>
  )
}
