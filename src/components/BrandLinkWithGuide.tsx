import React from 'react';
import { Sparkles } from 'lucide-react';

export const GITHUB_REPO_URL = 'https://github.com/Misakago/langcore-live2d-studio';
export const BILIBILI_URL = '';
export const X_POST_URL = '';

export const XLogoIcon: React.FC<{ className?: string }> = ({ className = 'w-3.5 h-3.5' }) => (
  <Sparkles className={className} />
);
export const BilibiliLogoIcon: React.FC<{ className?: string }> = ({ className = 'w-4 h-4' }) => (
  <Sparkles className={className} />
);
export const GitHubLogoIcon: React.FC<{ className?: string }> = ({ className = 'w-4 h-4' }) => (
  <Sparkles className={className} />
);

interface BrandLinkWithGuideProps {
  suffix?: string;
}

export const BrandLinkWithGuide: React.FC<BrandLinkWithGuideProps> = ({ suffix }) => {
  return (
    <div className="relative flex items-center gap-2 min-w-0">
      <span
        className="inline-flex items-center justify-center w-6 h-6 rounded-full shrink-0"
        style={{
          background: 'linear-gradient(135deg, var(--md-sys-color-primary), var(--md-sys-color-secondary))',
          color: 'var(--md-sys-color-on-primary)',
          boxShadow: '0 0 12px color-mix(in srgb, var(--md-sys-color-primary) 42%, transparent)',
        }}
      >
        <Sparkles className="w-3.5 h-3.5" />
      </span>
      <h1 className="text-[14px] font-semibold tracking-[-0.015em] truncate">
        {suffix || 'Claude娘 Live2D Studio'}
      </h1>
    </div>
  );
};
