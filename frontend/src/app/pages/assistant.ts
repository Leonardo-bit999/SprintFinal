import { Component, OnChanges, SimpleChanges, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ApiService } from '../core/api.service';
import { ChatMessage } from '../core/models';
import { errorMessage } from '../core/util';

const SUGGESTIONS = [
  'Quais documentos preciso apresentar na inscrição?',
  'Quais são as datas importantes?',
  'Qual o valor da taxa de inscrição?',
  'Quais são os requisitos para participar?',
];

@Component({
  selector: 'app-assistant',
  imports: [FormsModule],
  template: `
    <div class="card">
      @if (loading()) {
        <div class="assistant-loading"><span class="loading-spinner"></span> Preparando a conversa…</div>
      }

      @if (!messages().length && !loading()) {
        <p class="muted">
          Pergunte qualquer coisa sobre o edital. Cada resposta mostra as páginas de onde veio. Se a
          informação não estiver no edital, o assistente diz que não encontrou.
        </p>
        <div class="suggestions">
          @for (s of suggestions; track s) {
            <button class="btn btn-light btn-sm" type="button" [disabled]="!conversationId()"
                    (click)="ask(s)">{{ s }}</button>
          }
        </div>
      }

      <div class="chat" aria-live="polite">
        @for (m of messages(); track m.id) {
          @if (m.role === 'user') {
            <div class="bubble bubble-user">{{ m.content }}</div>
          } @else {
            <div class="bubble bubble-bot">
              <span class="reply">{{ m.content }}</span>
              @if (m.insufficient_context) {
                <div class="msg msg-warn small" style="margin: 8px 0 0">
                  O edital não traz o suficiente para responder por completo. Confira o documento
                  original.
                </div>
              }
              @if (m.sources.length) {
                <div class="sources">
                  @for (s of m.sources; track s.chunk_id) {
                    <details class="source">
                      <summary>
                        {{ s.page_start === s.page_end ? 'pág. ' + s.page_start : 'págs. ' + s.page_start + ' a ' + s.page_end }}
                      </summary>
                      {{ s.excerpt }}
                    </details>
                  }
                </div>
              }
            </div>
          }
        }
        @if (sending()) {
          <div class="bubble bubble-bot muted">Procurando no edital…</div>
        }
      </div>

      @if (error()) {
        <div class="msg msg-error" role="alert">{{ error() }}</div>
      }

      <form class="chat-form" (ngSubmit)="ask(text)">
        <input type="text" name="q" [(ngModel)]="text" maxlength="2000" autocomplete="off"
               placeholder="Digite sua pergunta" aria-label="Sua pergunta sobre o edital"
               [disabled]="!conversationId() || sending()">
        <button class="btn" type="submit"
                [disabled]="!conversationId() || sending() || !text.trim()">Enviar</button>
      </form>
    </div>
  `,
})
export class AssistantComponent implements OnChanges {
  readonly documentId = input.required<string>();

  private readonly api = inject(ApiService);
  protected readonly suggestions = SUGGESTIONS;
  protected readonly messages = signal<ChatMessage[]>([]);
  protected readonly conversationId = signal<string | null>(null);
  protected readonly loading = signal(true);
  protected readonly sending = signal(false);
  protected readonly error = signal('');
  protected text = '';

  ngOnChanges(changes: SimpleChanges): void {
    if (!changes['documentId']) return;
    this.loadConversation();
  }

  private loadConversation(): void {
    const id = this.documentId();
    this.messages.set([]);
    this.conversationId.set(null);
    this.loading.set(true);
    this.sending.set(false);
    this.error.set('');

    this.api.listConversations(id).subscribe({
      next: (list) => {
        if (list.length) {
          this.openConversation(list[0].id);
        } else {
          this.api.createConversation(id).subscribe({
            next: (c) => this.openConversation(c.id),
            error: (e) => this.fail(e),
          });
        }
      },
      error: (e) => this.fail(e),
    });
  }

  private openConversation(id: string): void {
    this.conversationId.set(id);
    this.api.messages(id).subscribe({
      next: (msgs) => {
        this.messages.set(msgs);
        this.loading.set(false);
      },
      error: (e) => this.fail(e),
    });
  }

  private fail(e: unknown): void {
    this.loading.set(false);
    this.sending.set(false);
    this.error.set(errorMessage(e));
  }

  protected ask(question: string): void {
    const content = question.trim();
    const conversation = this.conversationId();
    if (!content || !conversation || this.sending()) return;

    this.error.set('');
    this.sending.set(true);
    this.text = '';

    this.api.sendMessage(conversation, content).subscribe({
      next: (res) => {
        this.messages.update((list) => [...list, res.user_message, res.assistant_message]);
        this.sending.set(false);
      },
      error: (e) => {
        this.fail(e);
        this.text = content; // devolve o texto para o usuário tentar de novo
      },
    });
  }
}
