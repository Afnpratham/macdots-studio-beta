import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "MacDots Studio — Private Beta",
  description: "Your friendly AI content team. Private beta for creators.",
  robots: { index: false, follow: false }
};
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
