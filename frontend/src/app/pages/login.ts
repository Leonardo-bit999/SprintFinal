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
    <main class="auth-page">
      <section class="auth-visual">
        <a class="auth-brand" routerLink="/" aria-label="Edital Inteligente">
          <span class="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
              <path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21z"/>
              <path d="M4 5.5v13A2.5 2.5 0 0 1 6.5 16H20"/>
              <path d="m9 9 2 2 4-4"/>
            </svg>
          </span>
          <span>Edital Inteligente</span>
        </a>

        <div class="auth-visual-content">
          <span class="auth-overline"><span></span> SUA PREPARAÇÃO, MAIS ORGANIZADA</span>
          <h1>Seu próximo passo começa com <em>clareza.</em></h1>
          <p>
            Entenda o edital, acompanhe datas importantes e tire dúvidas sobre o documento sem
            precisar se perder em dezenas de páginas.
          </p>

          <div class="auth-benefits">
            <div class="auth-benefit">
              <span class="benefit-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M6 3h9l5 5v13H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M14 3v6h6M8 14h8M8 18h6"/>
                </svg>
              </span>
              <span><strong>Resumo inteligente</strong><small>O que importa, organizado para você.</small></span>
            </div>
            <div class="auth-benefit">
              <span class="benefit-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                  <rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18M8 14h3M8 17h6"/>
                </svg>
              </span>
              <span><strong>Prazos em destaque</strong><small>Datas e documentos sem perder o foco.</small></span>
            </div>
            <div class="auth-benefit">
              <span class="benefit-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8z"/>
                </svg>
              </span>
              <span><strong>Assistente com fontes</strong><small>Respostas ligadas às páginas do edital.</small></span>
            </div>
          </div>
        </div>

        <div class="auth-visual-footer">
          <span>Feito para deixar sua jornada mais simples.</span>
          <span class="visual-footer-mark">EI <span>·</span> EDITAL INTELIGENTE</span>
        </div>
      </section>

      <section class="auth-form-panel">
        <div class="auth-form-inner">
          <span class="form-eyebrow">{{ mode() === 'login' ? 'BEM-VINDO DE VOLTA' : 'COMECE POR AQUI' }}</span>
          <h2>{{ mode() === 'login' ? 'Acesse sua conta' : 'Crie seu espaço' }}</h2>
          <p class="auth-subtitle">
            {{ mode() === 'login' ? 'Entre para continuar organizando sua preparação.' : 'Cadastre-se para organizar seus editais em um só lugar.' }}
          </p>

          <div class="tabs auth-tabs" role="tablist" aria-label="Acesso à conta">
            <button class="tab" role="tab" type="button" [attr.aria-selected]="mode() === 'login'"
                    (click)="mode.set('login'); error.set('')">Entrar</button>
            <button class="tab" role="tab" type="button" [attr.aria-selected]="mode() === 'register'"
                    (click)="mode.set('register'); error.set('')">Criar conta</button>
          </div>

          <form class="auth-form" (ngSubmit)="submit()" #form="ngForm">
            @if (mode() === 'register') {
              <div class="field">
                <label for="name">Nome completo</label>
                <input id="name" name="name" type="text" autocomplete="name" required minlength="2"
                       placeholder="Como podemos chamar você?" [(ngModel)]="name">
              </div>
            }

            <div class="field">
              <label for="email">E-mail</label>
              <input id="email" name="email" type="email" autocomplete="email" required
                     placeholder="voce@exemplo.com" [(ngModel)]="email">
            </div>

            <div class="field">
              <div class="field-label-row">
                <label for="password">Senha</label>
                @if (mode() === 'register') {
                  <span class="field-hint">Mínimo de 8 caracteres</span>
                }
              </div>
              <input id="password" name="password" type="password" required minlength="8"
                     [autocomplete]="mode() === 'login' ? 'current-password' : 'new-password'"
                     placeholder="Digite sua senha" [(ngModel)]="password">
            </div>

            @if (error()) {
              <div class="msg msg-error" role="alert">{{ error() }}</div>
            }

            <button class="btn btn-primary btn-block auth-submit" type="submit" [disabled]="loading() || form.invalid">
              {{ loading() ? 'Aguarde…' : mode() === 'login' ? 'Entrar na minha conta' : 'Criar conta e continuar' }}
              @if (!loading()) {
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <path d="M5 12h14M13 6l6 6-6 6"/>
                </svg>
              }
            </button>
          </form>

          <div class="auth-security">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3"/>
            </svg>
            <span>Seus documentos são privados e vinculados à sua conta.</span>
          </div>

          <p class="auth-disclaimer">
            Use apenas editais públicos. Não envie documentos com dados pessoais. Você pode excluir
            seus documentos a qualquer momento.
          </p>
        </div>
      </section>
    </main>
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
