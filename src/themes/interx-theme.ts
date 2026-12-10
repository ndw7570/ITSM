import {defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral';

export const interxTheme = defineTheme({
  name: 'interx',
  extends: neutralTheme,
  tokens: {
    '--color-accent': ['#BF5700', '#FF8000'],
    '--color-on-accent': ['#FFFFFF', '#111111'],
    '--color-accent-muted': ['#FFEAD6', '#4A2410'],
    '--color-text-accent': ['#BF5700', '#FF8000'],
    '--color-icon-accent': ['#BF5700', '#FF8000'],
    '--color-background-body': ['#F5F1EB', '#1C1915'],
    '--color-background-muted': ['#F5F1EB', '#1C1915'],
    '--color-background-card': ['#FFFFFF', '#1C1915'],
    '--color-background-surface': ['#FFFDFA', '#262220'],
    '--color-background-popover': ['#FFFFFF', '#1C1915'],
    '--color-border-emphasized': ['#DED5CA', '#4A423B'],
    '--color-border-gray': ['#DED5CA', '#2A2521'],
    '--color-border-control': ['#8A7F74', '#7A6F65'],
    '--color-text-primary': ['#1F1A14', '#FBF7F2'],
    '--color-icon-primary': ['#1F1A14', '#FBF7F2'],
    '--color-text-secondary': ['#5A5048', '#A69C92'],
    '--color-icon-secondary': ['#7A6E63', '#A69C92'],
  },
});
