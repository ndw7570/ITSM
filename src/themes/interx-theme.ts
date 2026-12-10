import {defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral';

export const interxTheme = defineTheme({
  name: 'interx',
  extends: neutralTheme,
  tokens: {
    '--color-accent': ['#FF8000', '#FF8000'],
    '--color-on-accent': ['#111111', '#111111'],
    '--color-accent-muted': ['#FFEAD6', '#4A2410'],
    '--color-text-accent': ['#B85600', '#FF8000'],
    '--color-icon-accent': ['#B85600', '#FF8000'],
  },
});
