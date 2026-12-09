import {StrictMode} from 'react';
import {createRoot} from 'react-dom/client';
import {Theme} from '@astryxdesign/core/theme';
import '@astryxdesign/core/reset.css';
import '@astryxdesign/core/astryx.css';
import {interxTheme} from './themes/interx';
import './themes/interx.css';
import FormWizardPage from './app/page';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Theme theme={interxTheme}>
      <FormWizardPage />
    </Theme>
  </StrictMode>,
);
