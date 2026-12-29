import { Component, inject } from '@angular/core';
import { RouterLink, RouterOutlet } from '@angular/router';

import { AuthService } from './core/auth.service';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink],
  template: `
    <header class="topbar">
      <a class="brand" routerLink="/" aria-label="Edital Inteligente, página inicial">
        <span class="brand-mark" aria-hidden="true">E</span>
        <span>Edital Inteligente</span>
      </a>
      @if (auth.token()) {
        <div class="topbar-user">
          @if (auth.user(); as user) {
            <span class="topbar-name">{{ user.name }}</span>
          }
          <button class="btn btn-ghost btn-sm" type="button" (click)="auth.logout()">Sair</button>
        </div>
      }
    </header>

    <main class="container">
      <router-outlet />
    </main>

    <footer class="footer">
      A IA é um apoio. O edital oficial é sempre a fonte válida: confira as informações importantes
      antes de agir.
    </footer>
  `,
})
export class App {
  protected readonly auth = inject(AuthService);
}
