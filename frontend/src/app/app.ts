import { Component, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { AuthService } from './core/auth.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  template: `
    @if (auth.token()) {
      <div class="app-shell">
        <aside class="sidebar">
          <a class="brand" routerLink="/" aria-label="Edital Inteligente, página inicial">
            <span class="brand-mark" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21z"/>
                <path d="M4 5.5v13A2.5 2.5 0 0 1 6.5 16H20"/>
                <path d="m9 9 2 2 4-4"/>
              </svg>
            </span>
            <span class="brand-copy">
              <strong>Edital Inteligente</strong>
              <small>ORGANIZE SUA JORNADA</small>
            </span>
          </a>

          <div class="sidebar-divider"></div>

          <nav class="side-nav" aria-label="Navegação principal">
            <span class="nav-caption">ESPAÇO DE TRABALHO</span>
            <a class="nav-link" routerLink="/" routerLinkActive="active" [routerLinkActiveOptions]="{ exact: true }">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/>
                <rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>
              </svg>
              <span>Meus editais</span>
              <span class="nav-arrow" aria-hidden="true">›</span>
            </a>
          </nav>

          <div class="sidebar-note">
            <span class="note-icon" aria-hidden="true">✦</span>
            <strong>Mais clareza na preparação</strong>
            <p>Resumos, prazos e respostas organizados em um só lugar.</p>
          </div>

          <div class="sidebar-bottom">
            <div class="privacy-mark" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11z"/>
                <path d="m9 12 2 2 4-4"/>
              </svg>
            </div>
            <span>Consulte sempre o edital oficial antes de tomar decisões.</span>
          </div>
        </aside>

        <div class="app-main">
          <header class="topbar">
            <div class="topbar-context">
              <span class="topbar-kicker">SUA ÁREA DE ORGANIZAÇÃO</span>
              <strong>Centralize sua preparação.</strong>
            </div>
            <div class="topbar-user">
              @if (auth.user(); as user) {
                <span class="user-avatar" aria-hidden="true">{{ user.name.slice(0, 1).toUpperCase() }}</span>
                <span class="user-identity">
                  <strong>{{ user.name }}</strong>
                  <small>Conta pessoal</small>
                </span>
              }
              <button class="btn btn-ghost btn-sm logout-btn" type="button" (click)="auth.logout()">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <path d="M10 17l5-5-5-5"/><path d="M15 12H3"/><path d="M12 3h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-6"/>
                </svg>
                Sair
              </button>
            </div>
          </header>

          <main class="container">
            <router-outlet />
          </main>

          <footer class="footer">
            A inteligência artificial é um apoio. O edital oficial continua sendo a fonte válida.
          </footer>
        </div>
      </div>
    } @else {
      <div class="auth-shell">
        <router-outlet />
      </div>
    }
  `,
})
export class App {
  protected readonly auth = inject(AuthService);
}
