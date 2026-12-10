import {defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral';

export const interxTheme = defineTheme({
  name: 'interx',
  extends: neutralTheme,
  tokens: {
    '--color-accent': ['#C2410C', '#FF922B'],
    '--color-accent-muted': ['#FFE4D1', '#4A2410'],
    '--color-text-accent': ['#C2410C', '#FFA366'],
    '--color-icon-accent': ['#C2410C', '#FFA366'],
  },
});
