import { bootstrapApplication } from '@angular/platform-browser';
import { appConfig } from './app/app.config';
import { App } from './app/app';
import { APP_SETTINGS, AppSettings } from './app/core/config';

/**
 * A URL da API vem de public/config.json, lido na inicialização.
 * Assim dá para trocar o endereço do backend sem recompilar o projeto.
 */
async function loadSettings(): Promise<AppSettings> {
  try {
    const response = await fetch('config.json', { cache: 'no-store' });
    const data = await response.json();
    return { apiUrl: String(data.apiUrl ?? '').replace(/\/+$/, '') };
  } catch {
    return { apiUrl: 'http://127.0.0.1:8000' };
  }
}

loadSettings().then((settings) =>
  bootstrapApplication(App, {
    ...appConfig,
    providers: [
      ...appConfig.providers,
      { provide: APP_SETTINGS, useValue: settings },
    ],
  }).catch((err) => console.error(err)),
);
