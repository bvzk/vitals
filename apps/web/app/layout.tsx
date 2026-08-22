import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Vitals — Personal health analytics",
  description: "Understand how what you do affects your body."
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
