import type { Metadata } from 'next';
import { Providers } from './providers';
import './globals.css';

export const metadata: Metadata = {
  title: 'DenialAI — Healthcare Denial Prediction & Prevention',
  description: 'Enterprise AI-powered Revenue Cycle Management platform with ML-driven denial prediction, workflow automation, and intelligent recommendations.',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
