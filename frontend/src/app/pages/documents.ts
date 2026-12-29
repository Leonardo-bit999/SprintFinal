import { DatePipe } from '@angular/common';
import { Component, DestroyRef, OnInit, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService } from '../core/api.service';
import { DashboardSummary, Doc } from '../core/models';
import { STATUS_LABEL, errorMessage } from '../core/util';
import { AssistantComponent } from './assistant';

@Component({
  selector: 'app-documents',
  imports: [RouterLink, DatePipe, AssistantComponent],
  template: `
    <section class="dashboard-page">
      <div class="page-heading">
        <div>
          <span class="eyebrow">VISÃO GERAL</span>
          <h1>Seu espaço de editais</h1>
          <p>Acompanhe documentos, prazos e tudo o que precisa para seguir em frente.</p>
        </div>
        <div class="heading-actions">
          <input #file type="file" accept="application/pdf,.pdf" hidden (change)="upload(file)">
          <button class="btn btn-primary" type="button" [disabled]="uploading()" (click)="file.click()">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M12 16V4m-4 4 4-4 4 4"/><path d="M20 16.5v2A1.5 1.5 0 0 1 18.5 20h-13A1.5 1.5 0 0 1 4 18.5v-2"/>
            </svg>
            {{ uploading() ? 'Enviando edital…' : 'Adicionar edital' }}
          </button>
        </div>
      </div>

      @if (error()) {
        <div class="msg msg-error dashboard-error" role="alert">{{ error() }}</div>
      }

      <div class="metric-grid">
        <article class="metric-card">
          <div class="metric-top">
            <span class="metric-icon metric-icon-blue" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <path d="M6 3h9l5 5v13H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M14 3v6h6M8 14h8M8 18h5"/>
              </svg>
            </span>
            <span class="metric-label">EDITAIS CADASTRADOS</span>
          </div>
          <strong>{{ summary()?.stats?.total_documents ?? docs().length }}</strong>
          <small>Documentos na sua conta</small>
        </article>

        <article class="metric-card">
          <div class="metric-top">
            <span class="metric-icon metric-icon-green" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="12" r="9"/><path d="m8 12 2.5 2.5L16 9"/>
              </svg>
            </span>
            <span class="metric-label">ANÁLISES CONCLUÍDAS</span>
          </div>
          <strong>{{ summary()?.stats?.completed_documents ?? 0 }}</strong>
          <small>Editais prontos para consulta</small>
        </article>

        <article class="metric-card">
          <div class="metric-top">
            <span class="metric-icon metric-icon-amber" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18M8 14h3"/>
              </svg>
            </span>
            <span class="metric-label">TAREFAS PENDENTES</span>
          </div>
          <strong>{{ summary()?.stats?.pending_tasks ?? 0 }}</strong>
          <small>Itens para organizar</small>
        </article>

        <article class="metric-card" [class.metric-card-alert]="(summary()?.stats?.overdue_tasks ?? 0) > 0">
          <div class="metric-top">
            <span class="metric-icon metric-icon-red" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>
              </svg>
            </span>
            <span class="metric-label">PRAZOS ATRASADOS</span>
          </div>
          <strong>{{ summary()?.stats?.overdue_tasks ?? 0 }}</strong>
          <small>Precisam da sua atenção</small>
        </article>
      </div>

      @if (processingDocs().length) {
        <div class="dashboard-status-message">
          <span class="loading-spinner" aria-hidden="true"></span>
          <span><strong>{{ processingDocs().length }} {{ processingDocs().length === 1 ? 'edital está sendo analisado' : 'editais estão sendo analisados' }}.</strong> O conteúdo será atualizado automaticamente quando a análise terminar.</span>
        </div>
      }
      @if (failedDocs().length) {
        <div class="dashboard-status-message dashboard-status-warning">
          <span aria-hidden="true">!</span>
          <span><strong>{{ failedDocs().length }} {{ failedDocs().length === 1 ? 'análise precisa' : 'análises precisam' }} de atenção.</strong> Abra o edital para consultar o erro e tentar novamente.</span>
        </div>
      }

      <div class="dashboard-grid">
        <section class="panel documents-panel">
          <div class="panel-heading">
            <div>
              <span class="eyebrow">SUA BIBLIOTECA</span>
              <h2>Seus documentos</h2>
              <p>Abra um edital para consultar a análise e continuar sua organização.</p>
            </div>
            <span class="panel-count">{{ docs().length }} {{ docs().length === 1 ? 'edital' : 'editais' }}</span>
          </div>

          @if (loading()) {
            <div class="loading-state"><span class="loading-spinner"></span> Carregando seus editais…</div>
          } @else if (!docs().length) {
            <div class="empty-state">
              <div class="empty-illustration" aria-hidden="true">
                <svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M17 8h21l11 11v33H17a4 4 0 0 1-4-4V12a4 4 0 0 1 4-4z"/>
                  <path d="M38 8v12h11M23 31h20M23 39h14"/>
                  <circle cx="45" cy="45" r="10" fill="currentColor" fill-opacity=".08"/>
                  <path d="M45 40v10M40 45h10"/>
                </svg>
              </div>
              <h3>Seu primeiro edital começa aqui</h3>
              <p>Envie um PDF para receber um resumo, identificar datas e documentos e conversar com o assistente.</p>
              <button class="btn btn-primary" type="button" [disabled]="uploading()" (click)="file.click()">
                {{ uploading() ? 'Enviando…' : 'Enviar meu primeiro edital' }}
              </button>
              <small>PDF com texto selecionável · até 20 MB</small>
            </div>
          } @else {
            <div class="document-list">
              @for (d of docs(); track d.id) {
                <article class="document-row">
                  <div class="document-file-icon" aria-hidden="true">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                      <path d="M6 3h9l5 5v13H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M14 3v6h6M8 14h8M8 18h5"/>
                    </svg>
                  </div>
                  <div class="document-info">
                    <a class="doc-title" [routerLink]="['/editais', d.id]">{{ d.title }}</a>
                    <span class="document-meta">
                      {{ d.page_count ?? '?' }} páginas <span>·</span> adicionado em {{ d.created_at | date: 'dd/MM/yyyy' }}
                    </span>
                    @if (d.processing_status === 'processing') {
                      <span class="document-processing-hint"><span class="loading-spinner"></span> Analisando PDF · atualização automática</span>
                    } @else if (d.processing_status === 'error') {
                      <span class="document-processing-hint document-processing-error">A análise precisa ser repetida.</span>
                    }
                  </div>
                  <div class="document-actions">
                    <span class="badge" [class]="'badge badge-' + d.processing_status">{{ label(d.processing_status) }}</span>
                    <a class="btn btn-light btn-sm" [routerLink]="['/editais', d.id]">Abrir edital</a>
                    <button class="icon-button danger-icon" type="button" aria-label="Excluir edital"
                            title="Excluir edital" [disabled]="d.processing_status === 'processing'"
                            (click)="remove(d)">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                        <path d="M3 6h18M8 6V4h8v2m3 0-1 14H6L5 6m4 4v6m6-6v6"/>
                      </svg>
                    </button>
                  </div>
                </article>
              }
            </div>
          }
        </section>

        <aside class="dashboard-aside">
          <section class="panel assistant-panel">
            <div class="panel-heading">
              <div>
                <span class="eyebrow">SEU ASSISTENTE</span>
                <h2>Pergunte ao seu edital</h2>
                <p>Respostas baseadas no documento, com indicação das páginas consultadas.</p>
              </div>
              <span class="assistant-sparkle" aria-hidden="true">✦</span>
            </div>

            @if (completedDocs().length) {
              <label class="assistant-select-label" for="assistant-document">EDITAL CONSULTADO</label>
              <select id="assistant-document" class="assistant-select"
                      [value]="assistantDocId() ?? ''"
                      (change)="selectAssistantDocument($event)">
                @for (d of completedDocs(); track d.id) {
                  <option [value]="d.id">{{ d.title }}</option>
                }
              </select>

              @if (assistantDocId(); as activeDocumentId) {
                <app-assistant [documentId]="activeDocumentId" />
              }
            } @else {
              <div class="assistant-empty">
                @if (processingDocs().length) {
                  <span class="assistant-empty-icon"><span class="loading-spinner"></span></span>
                  <strong>Seu edital está sendo preparado.</strong>
                  <p>Assim que a análise terminar, você poderá perguntar sobre requisitos, documentos e prazos por aqui.</p>
                  <small>A tela atualiza automaticamente.</small>
                } @else if (docs().length) {
                  <span class="assistant-empty-icon" aria-hidden="true">✧</span>
                  <strong>Conclua uma análise para conversar.</strong>
                  <p>Abra um edital com erro para tentar novamente ou aguarde a análise em andamento.</p>
                } @else {
                  <span class="assistant-empty-icon" aria-hidden="true">✧</span>
                  <strong>Seu assistente está esperando o primeiro edital.</strong>
                  <p>Adicione um PDF. Depois da análise, você poderá conversar com a IA neste espaço.</p>
                }
              </div>
            }
          </section>

          <section class="panel deadlines-panel">
            <div class="panel-heading compact-heading">
              <div>
                <span class="eyebrow">FIQUE ATENTO</span>
                <h2>Próximos prazos</h2>
              </div>
              <span class="deadline-calendar" aria-hidden="true">◷</span>
            </div>
            @if (summary()?.upcoming_tasks?.length) {
              @for (t of summary()!.upcoming_tasks; track t.id) {
                <a class="deadline-row" [routerLink]="['/editais', t.document_id]">
                  <span class="deadline-date">
                    <strong>{{ t.due_date | date: 'dd' }}</strong>
                    <small>{{ t.due_date | date: 'MMM' }}</small>
                  </span>
                  <span class="deadline-info">
                    <strong>{{ t.title }}</strong>
                    <small>{{ t.document_title }}</small>
                  </span>
                  <span class="deadline-chevron" aria-hidden="true">›</span>
                </a>
              }
            } @else {
              <div class="no-deadlines">
                <span aria-hidden="true">✓</span>
                <p>Nenhum prazo próximo por enquanto.</p>
              </div>
            }
          </section>
        </aside>
      </div>

      <p class="upload-footnote">Aceitamos PDFs com texto selecionável de até 20 MB. Arquivos escaneados não são processados nesta versão.</p>
    </section>
  `,
})
export class DocumentsPage implements OnInit {
  private readonly api = inject(ApiService);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly docs = signal<Doc[]>([]);
  protected readonly summary = signal<DashboardSummary | null>(null);
  protected readonly completedDocs = computed(() => this.docs().filter((d) => d.processing_status === 'completed'));
  protected readonly processingDocs = computed(() => this.docs().filter((d) => d.processing_status === 'processing'));
  protected readonly failedDocs = computed(() => this.docs().filter((d) => d.processing_status === 'error'));
  protected readonly assistantDocId = signal<string | null>(null);
  protected readonly loading = signal(true);
  protected readonly uploading = signal(false);
  protected readonly error = signal('');

  protected label(status: string): string {
    return STATUS_LABEL[status] ?? status;
  }

  ngOnInit(): void {
    this.load();

    // Enquanto algum edital estiver sendo analisado, atualiza a lista.
    const timer = setInterval(() => {
      if (this.docs().some((d) => d.processing_status === 'processing')) this.load();
    }, 6000);
    this.destroyRef.onDestroy(() => clearInterval(timer));
  }

  private load(): void {
    this.api.listDocuments().subscribe({
      next: (docs) => {
        this.docs.set(docs);
        const completed = docs.filter((d) => d.processing_status === 'completed');
        const selected = this.assistantDocId();
        if (!selected || !completed.some((d) => d.id === selected)) {
          this.assistantDocId.set(completed[0]?.id ?? null);
        }
        this.loading.set(false);
      },
      error: (e) => {
        this.loading.set(false);
        this.error.set(errorMessage(e));
      },
    });
    this.api.dashboard().subscribe({
      next: (s) => this.summary.set(s),
      error: () => undefined,
    });
  }

  protected selectAssistantDocument(event: Event): void {
    const select = event.target as HTMLSelectElement;
    this.assistantDocId.set(select.value || null);
  }

  protected upload(input: HTMLInputElement): void {
    const file = input.files?.[0];
    input.value = '';
    if (!file) return;

    this.error.set('');
    this.uploading.set(true);

    this.api.uploadDocument(file).subscribe({
      next: (doc) => {
        // Já inicia a análise para o usuário não precisar de outro clique.
        this.api.analyze(doc.id).subscribe({
          next: () => this.finishUpload(),
          error: (e) => {
            this.finishUpload();
            this.error.set(errorMessage(e));
          },
        });
      },
      error: (e) => {
        this.uploading.set(false);
        this.error.set(errorMessage(e, 'Não foi possível enviar o arquivo.'));
      },
    });
  }

  private finishUpload(): void {
    this.uploading.set(false);
    this.load();
  }

  protected remove(doc: Doc): void {
    if (!confirm(`Excluir "${doc.title}"? Isso apaga também a análise, o chat e o checklist.`)) {
      return;
    }
    this.api.deleteDocument(doc.id).subscribe({
      next: () => this.load(),
      error: (e) => this.error.set(errorMessage(e)),
    });
  }
}
