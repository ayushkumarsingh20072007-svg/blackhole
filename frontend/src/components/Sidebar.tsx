"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Compass,
  Clock,
  Grid3X3,
  Orbit,
  Zap,
  BookOpen,
  Menu,
  X,
  ShieldCheck,
  Activity,
  Atom,
  Aperture,
  Sparkles,
  Waves,
  Radio,
  Split,
  Share2,
} from "lucide-react";

interface NavItem {
  name: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  tag?: string;
}

const NAV_ITEMS: NavItem[] = [
  { name: "Overview", href: "/", icon: LayoutDashboard },
  { name: "Relativistic Imaging", href: "/relativistic-imaging", icon: Aperture, tag: "Day 14 Lab" },
  { name: "Spectral Imaging", href: "/spectral-imaging", icon: Sparkles, tag: "Day 16" },
  { name: "Polarized Imaging", href: "/polarized-imaging", icon: Waves, tag: "Day 17" },
  { name: "Magnetized Plasma", href: "/magnetized-plasma", icon: Activity, tag: "Day 18" },
  { name: "Plasma Refraction", href: "/plasma-refraction", icon: Radio, tag: "Day 19" },
  { name: "Magnetoionic Rays", href: "/magnetoionic-ray-tracing", icon: Split, tag: "Day 20" },
  { name: "Coupled Polarization", href: "/coupled-polarization", icon: Share2, tag: "Day 21" },
  { name: "3D Black Hole Lab", href: "/black-hole-3d", icon: Atom, tag: "Day 13 3D" },
  { name: "Black Hole Explorer", href: "/explorer", icon: Compass, tag: "Day 1-2" },
  { name: "Time Dilation Lab", href: "/time-dilation", icon: Clock, tag: "Day 3" },
  { name: "Spacetime Geometry", href: "/spacetime", icon: Grid3X3, tag: "Day 4" },
  { name: "Photon Orbit Lab", href: "/photon-orbits", icon: Orbit, tag: "Day 5" },
  { name: "Photon Trajectory Lab", href: "/photon-trajectories", icon: Zap, tag: "Day 6" },
  { name: "Physics Library", href: "/library", icon: BookOpen, tag: "Docs" },
];

export default function Sidebar() {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <>
      {/* Mobile Top Header */}
      <header className="lg:hidden sticky top-0 z-50 flex items-center justify-between px-4 py-3 bg-slate-950/90 backdrop-blur-md border-b border-slate-800">
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-full bg-gradient-to-tr from-amber-500 to-orange-600 flex items-center justify-center shadow-md shadow-orange-500/20">
            <div className="w-2.5 h-2.5 rounded-full bg-slate-950 border border-amber-300"></div>
          </div>
          <span className="font-extrabold text-sm tracking-wider bg-gradient-to-r from-slate-100 via-sky-300 to-orange-400 bg-clip-text text-transparent">
            EVENT HORIZON
          </span>
        </div>
        <button
          onClick={() => setMobileOpen(!mobileOpen)}
          className="p-1.5 rounded-lg border border-slate-800 bg-slate-900 text-slate-300 hover:text-white"
          aria-label="Toggle Navigation"
        >
          {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </header>

      {/* Mobile Backdrop */}
      {mobileOpen && (
        <div
          className="lg:hidden fixed inset-0 z-40 bg-black/80 backdrop-blur-sm"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Sidebar Panel (Desktop Sticky + Mobile Slide-over) */}
      <aside
        className={`fixed top-0 bottom-0 left-0 z-50 w-72 bg-slate-950/95 lg:bg-slate-950/60 lg:backdrop-blur-xl border-r border-slate-800/80 flex flex-col justify-between transition-transform duration-300 ease-in-out lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Brand Header */}
        <div className="p-6 border-b border-slate-800/80">
          <Link href="/" onClick={() => setMobileOpen(false)} className="flex items-center gap-3 group">
            <div className="relative w-9 h-9 rounded-full bg-gradient-to-tr from-amber-500 via-orange-600 to-rose-600 flex items-center justify-center shadow-lg shadow-orange-500/25 group-hover:scale-105 transition-transform">
              <div className="w-3.5 h-3.5 rounded-full bg-black border border-amber-200"></div>
              <div className="absolute inset-0 rounded-full border border-sky-400/40 animate-ping opacity-25"></div>
            </div>
            <div>
              <div className="font-extrabold text-base tracking-widest bg-gradient-to-r from-slate-100 via-sky-200 to-orange-300 bg-clip-text text-transparent">
                EVENT HORIZON
              </div>
              <div className="text-[10px] text-slate-400 font-mono tracking-tight uppercase">
                General Relativity Lab
              </div>
            </div>
          </Link>
        </div>

        {/* Navigation Items */}
        <nav className="flex-1 px-4 py-6 space-y-1.5 overflow-y-auto">
          <div className="px-3 mb-2 text-[10px] font-semibold text-slate-500 uppercase tracking-widest font-mono">
            Navigation Console
          </div>
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs font-medium transition-all group ${
                  isActive
                    ? "bg-gradient-to-r from-orange-500/15 via-sky-500/10 to-transparent border border-orange-500/30 text-white shadow-sm shadow-orange-500/10"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-900/60 border border-transparent"
                }`}
              >
                <div className="flex items-center gap-3">
                  <Icon
                    className={`w-4 h-4 transition-colors ${
                      isActive ? "text-orange-400" : "text-slate-500 group-hover:text-slate-300"
                    }`}
                  />
                  <span>{item.name}</span>
                </div>
                {item.tag && (
                  <span
                    className={`text-[9px] px-1.5 py-0.5 rounded font-mono ${
                      isActive
                        ? "bg-orange-500/20 text-orange-300 border border-orange-500/30"
                        : "bg-slate-900 text-slate-500 border border-slate-800"
                    }`}
                  >
                    {item.tag}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>

        {/* Bottom Engine Status Card */}
        <div className="p-4 border-t border-slate-800/80 bg-slate-950/40">
          <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800 text-[11px] space-y-2">
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-1.5 text-slate-300 font-semibold">
                <Atom className="w-3.5 h-3.5 text-cyan-400" /> GR Core Status
              </span>
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
            </div>
            <div className="text-slate-400 text-[10px] leading-tight">
              183 Scientific Unit Tests Passing (Day 1–6 Physics Engine)
            </div>
            <div className="pt-1.5 border-t border-slate-800/60 flex items-center justify-between text-[10px] text-slate-500 font-mono">
              <span>M_sun: 10.0</span>
              <span>r_s: 29.53 km</span>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}

