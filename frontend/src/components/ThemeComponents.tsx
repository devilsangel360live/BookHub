import React from 'react';
import { motion } from 'framer-motion';
import { CheckCircle2, Search, Filter, ChevronLeft, ChevronRight, Calendar, ArrowUpDown } from 'lucide-react';

// --- Minimal, elegant primitives (sans-serif, glass theme) ---
export const Chip = ({ children, active = false, onClick }: { children: React.ReactNode; active?: boolean; onClick?: () => void }) => (
  <button 
    onClick={onClick}
    className={`px-2.5 py-1 rounded-full text-xs border transition ${
      active 
        ? "bg-slate-900 text-white border-slate-900 shadow" 
        : "bg-white/80 dark:bg-white/5 border-black/10 dark:border-white/10 hover:bg-black/5 dark:hover:bg-white/10"
    }`}
  >
    {children}
  </button>
);

export const Pill = ({ children }: { children: React.ReactNode }) => (
  <span className="px-2 py-0.5 rounded-full text-[10px] font-medium bg-black/5 dark:bg-white/10 text-black/70 dark:text-white/80">
    {children}
  </span>
);

export const Input = (props: React.InputHTMLAttributes<HTMLInputElement>) => (
  <input 
    {...props} 
    className={`w-full h-9 rounded-lg pl-10 pr-3 bg-white/80 dark:bg-white/5 border border-black/10 dark:border-white/10 placeholder-black/50 dark:placeholder-white/40 focus:outline-none focus:ring-2 focus:ring-slate-900 ${props.className || ""}`} 
  />
);

export const Select = ({ label, options = [], value, onChange }: { 
  label: string; 
  options: Array<{ value: string; label: string }>; 
  value?: string;
  onChange?: (value: string) => void;
}) => (
  <label className="inline-flex items-center gap-2 text-xs text-black/70 dark:text-white/70">
    <span className="hidden sm:inline">{label}</span>
    <div className="relative">
      <select 
        value={value}
        onChange={(e) => onChange?.(e.target.value)}
        className="appearance-none text-xs pl-2 pr-7 py-1.5 rounded-md bg-white/80 dark:bg-white/5 border border-black/10 dark:border-white/10 focus:outline-none focus:ring-1 focus:ring-slate-900"
      >
        {options.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
      <ArrowUpDown size={12} className="absolute right-1.5 top-1/2 -translate-y-1/2 opacity-60" />
    </div>
  </label>
);

export const YearRange = ({ fromYear, toYear, onFromChange, onToChange }: {
  fromYear?: string;
  toYear?: string;
  onFromChange?: (value: string) => void;
  onToChange?: (value: string) => void;
}) => (
  <div className="flex items-center gap-1.5">
    <Calendar size={14} className="opacity-60"/>
    <input 
      type="number" 
      placeholder="From" 
      value={fromYear}
      onChange={(e) => onFromChange?.(e.target.value)}
      className="w-16 text-xs px-1.5 py-1 rounded-md bg-white/80 dark:bg-white/5 border border-black/10 dark:border-white/10 focus:outline-none focus:ring-1 focus:ring-slate-900"
    />
    <span className="text-xs text-black/50 dark:text-white/50">–</span>
    <input 
      type="number" 
      placeholder="To" 
      value={toYear}
      onChange={(e) => onToChange?.(e.target.value)}
      className="w-16 text-xs px-1.5 py-1 rounded-md bg-white/80 dark:bg-white/5 border border-black/10 dark:border-white/10 focus:outline-none focus:ring-1 focus:ring-slate-900"
    />
  </div>
);

export const Pagination = ({ 
  currentPage, 
  totalPages, 
  onPageChange 
}: { 
  currentPage: number; 
  totalPages: number; 
  onPageChange: (page: number) => void;
}) => (
  <div className="flex items-center justify-between mt-6">
    <button 
      onClick={() => onPageChange(currentPage - 1)}
      disabled={currentPage === 1}
      className="inline-flex items-center gap-1.5 px-2 h-8 rounded-md bg-white dark:bg-white/5 border border-black/10 dark:border-white/10 hover:bg-white text-xs disabled:opacity-50 disabled:cursor-not-allowed"
    >
      <ChevronLeft size={12}/> Prev
    </button>
    <div className="text-xs text-black/60 dark:text-white/60">
      Page <strong className="text-black/80 dark:text-white">{currentPage}</strong> of {totalPages}
    </div>
    <button 
      onClick={() => onPageChange(currentPage + 1)}
      disabled={currentPage === totalPages}
      className="inline-flex items-center gap-1.5 px-2 h-8 rounded-md bg-white dark:bg-white/5 border border-black/10 dark:border-white/10 hover:bg-white text-xs disabled:opacity-50 disabled:cursor-not-allowed"
    >
      Next <ChevronRight size={12}/>
    </button>
  </div>
);
