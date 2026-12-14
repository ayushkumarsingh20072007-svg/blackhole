import type { Metadata } from "next";
import "./globals.css";
import Sidebar from "@/components/Sidebar";

export const metadata: Metadata = {
  title: "EVENT HORIZON — General Relativity & Black Hole Laboratory",
  description: "Mathematically accurate General Relativistic black-hole simulation and gravitational time dilation laboratory based on Einstein's Field Equations.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="cosmic-bg selection:bg-orange-500 selection:text-black min-h-screen text-slate-100 antialiased">
        <div className="flex min-h-screen">
          <Sidebar />
          <div className="flex-1 lg:pl-72 flex flex-col min-h-screen w-full">
            {children}
          </div>
        </div>
      </body>
    </html>
  );
}
