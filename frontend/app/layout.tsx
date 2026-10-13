import type { Metadata, Viewport } from "next";
import { Noto_Sans_Sinhala, Noto_Sans_Tamil, Poppins } from "next/font/google";
import "./globals.css";

// Poppins is the UI font. It has no Sinhala or Tamil glyphs, so Noto fonts follow it in the stack.
const poppins = Poppins({ variable: "--font-poppins", subsets: ["latin"], weight: ["400", "500", "600", "700"], display: "swap" });
const sinhala = Noto_Sans_Sinhala({ variable: "--font-sinhala", subsets: ["sinhala"], display: "swap" });
const tamil = Noto_Sans_Tamil({ variable: "--font-tamil", subsets: ["tamil"], display: "swap" });

export const metadata: Metadata = {
  title: "Commerce LMS",
  description: "A friendly A/L Commerce learning platform for Sri Lanka",
  manifest: "/manifest.webmanifest",
};

export const viewport: Viewport = { themeColor: "#0278bd" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${poppins.variable} ${sinhala.variable} ${tamil.variable}`}>
      <body>{children}</body>
    </html>
  );
}
