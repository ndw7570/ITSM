import {defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral';

export const interxTheme = defineTheme({
  name: 'interx',
  extends: neutralTheme,
  tokens: {
    '--color-accent': ['#FF8000', '#FF8000'],
    '--color-on-accent': ['#FFFFFF', '#FFFFFF'],
    '--color-accent-muted': ['#FFEAD6', '#3D2A1A'],
    '--color-text-accent': ['#FF8000', '#FF8000'],
    '--color-icon-accent': ['#FF8000', '#FF8000'],
    '--color-background-body': ['#F1F3F6', '#101A30'],
    '--color-background-muted': ['#F1F3F6', '#101A30'],
    '--color-background-card': ['#FFFFFF', '#17243C'],
    '--color-background-surface': ['#FFFFFF', '#1C2A45'],
    '--color-background-popover': ['#FFFFFF', '#17243C'],
    '--color-border-emphasized': ['#CCD2D8', '#3A4760'],
    '--color-border-gray': ['#CCD2D8', '#2A3650'],
    '--color-border-control': ['#8B96A7', '#8B96A7'],
    '--color-text-secondary': ['#5B6472', '#AEB4BF'],
    '--color-icon-secondary': ['#8B96A7', '#AEB4BF'],
  },
});
