import { Injectable, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { tap } from 'rxjs';

import { ApiService } from './api.service';
import { User } from './models';

const TOKEN_KEY = 'edital_token';

/** Guarda o token no navegador e a sessão do usuário. */
@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  readonly token = signal<string | null>(this.readToken());
  readonly user = signal<User | null>(null);

  private readToken(): string | null {
    try {
      return localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  }

  login(email: string, password: string) {
    return this.api.login(email, password).pipe(
      tap((res) => {
        this.token.set(res.access_token);
        try {
          localStorage.setItem(TOKEN_KEY, res.access_token);
        } catch {
          /* sem armazenamento: a sessão dura até fechar a aba */
        }
      }),
    );
  }

  loadUser(): void {
    if (!this.token() || this.user()) return;
    this.api.me().subscribe({ next: (u) => this.user.set(u), error: () => undefined });
  }

  logout(): void {
    this.token.set(null);
    this.user.set(null);
    try {
      localStorage.removeItem(TOKEN_KEY);
    } catch {
      /* ignora */
    }
    this.router.navigate(['/entrar']);
  }
}
