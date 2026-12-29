import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';

import { ApiService } from '../core/api.service';
import { AuthService } from '../core/auth.service';
import { errorMessage } from '../core/util';

@Component({
  selector: 'app-login',
  imports: [FormsModule],
  template: `
    <section class="auth-wrap">
      <div class="auth-hero">
        <h1>Entenda seu edital sem se perder nas páginas</h1>
        <p>
          Envie o PDF e receba resumo, prazos e documentos exigidos, com a página de origem de cada
          informação. Tire dúvidas e acompanhe tudo em um checklist.
        </p>
      </div>

      <div class="card">
        <div class="tabs" role="tablist">
          <button class="tab" role="tab" type="button" [attr.aria-selected]="mode() === 'login'"
                  (click)="mode.set('login')">Entrar</button>
          <button class="tab" role="tab" type="button" [attr.aria-selected]="mode() === 'register'"
                  (click)="mode.set('register')">Criar conta</button>
        </div>

        <form (ngSubmit)="submit()" #form="ngForm">
          @if (mode() === 'register') {
            <div class="field">
              <label for="name">Nome</label>
              <input id="name" name="name" type="text" autocomplete="name" required minlength="2"
                     [(ngModel)]="name">
            </div>
          }
          <div class="field">
            <label for="email">E-mail</label>
            <input id="email" name="email" type="email" autocomplete="email" required
                   [(ngModel)]="email">
          </div>
          <div class="field">
            <label for="password">Senha</label>
            <input id="password" name="password" type="password" required minlength="8"
                   [autocomplete]="mode() === 'login' ? 'current-password' : 'new-password'"
                   [(ngModel)]="password">
            @if (mode() === 'register') {
              <span class="small muted">Mínimo de 8 caracteres.</span>
            }
          </div>

          @if (error()) {
            <div class="msg msg-error" role="alert">{{ error() }}</div>
          }

          <button class="btn btn-block" type="submit" [disabled]="loading() || form.invalid">
            {{ loading() ? 'Aguarde…' : mode() === 'login' ? 'Entrar' : 'Criar conta e entrar' }}
          </button>
        </form>

        <p class="small muted" style="margin-top: 12px">
          Use apenas editais públicos. Não envie documentos com dados pessoais. Você pode excluir
          seus documentos a qualquer momento.
        </p>
      </div>
    </section>
  `,
})
export class LoginPage {
  private readonly api = inject(ApiService);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  protected readonly mode = signal<'login' | 'register'>('login');
  protected readonly loading = signal(false);
  protected readonly error = signal('');

  protected name = '';
  protected email = '';
  protected password = '';

  protected submit(): void {
    this.error.set('');
    this.loading.set(true);

    const enter = () =>
      this.auth.login(this.email.trim(), this.password).subscribe({
        next: () => this.router.navigate(['/']),
        error: (e) => this.fail(e, 'E-mail ou senha incorretos.'),
      });

    if (this.mode() === 'login') {
      enter();
      return;
    }

    this.api.register(this.name.trim(), this.email.trim(), this.password).subscribe({
      next: enter,
      error: (e) => this.fail(e, 'Não foi possível criar a conta.'),
    });
  }

  private fail(e: unknown, fallback: string): void {
    this.loading.set(false);
    this.error.set(errorMessage(e, fallback));
  }
}
