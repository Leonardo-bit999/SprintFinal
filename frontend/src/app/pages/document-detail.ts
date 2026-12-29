import { DatePipe } from '@angular/common';
import { Component, DestroyRef, OnInit, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService } from '../core/api.service';
import { Analysis, Doc } from '../core/models';
import { STATUS_LABEL, errorMessage } from '../core/util';
import { AssistantComponent } from './assistant';
import { ChecklistComponent } from './checklist';

type Tab = 'resumo' | 'prazos' | 'checklist' | 'assistente';

@Component({
  selector: 'app-document-detail',
  imports: [RouterLink, DatePipe, ChecklistComponent, AssistantComponent],
  template: `
    <section class="detail-page">
      <a class="breadcrumb-link" routerLink="/">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="m15 18-6-6 6-6M9 12h12"/>
        </svg>
        Voltar para meus editais
      </a>

      @if (doc(); as d) {
        <div class="detail-heading">
          <div class="detail-title">
            <span class="eyebrow">VISUALIZAÇÃO DO DOCUMENTO</span>
            <h1>{{ analysis()?.document_title || d.title }}</h1>
            <div class="detail-meta">
              <span>{{ d.original_filename }}</span>
              <span>{{ d.page_count ?? '?' }} páginas</span>
              <span>Enviado em {{ d.created_at | date: 'dd/MM/yyyy' }}</span>
            </div>
          </div>
          <span class="badge detail-status" [class]="'badge badge-' + d.processing_status">
            <span class="status-dot"></span>{{ label(d.processing_status) }}
          </span>
        </div>

        @if (error()) {
          <div class="msg msg-error" role="alert">{{ error() }}</div>
        }

        @switch (d.processing_status) {
          @case ('processing') {
            <div class="status-panel">
              <div class="status-panel-icon processing-icon" aria-hidden="true">
                <span class="loading-spinner"></span>
              </div>
              <div>
                <span class="eyebrow">ANÁLISE EM ANDAMENTO</span>
                <h2>Estamos organizando seu edital.</h2>
                <p>Isso pode levar alguns minutos, principalmente em documentos longos. Você pode sair desta página: a análise continua e esta tela atualiza sozinha.</p>
              </div>
            </div>
          }
          @case ('pending') {
            <div class="status-panel">
              <div class="status-panel-icon" aria-hidden="true">↗</div>
              <div class="status-panel-copy">
                <span class="eyebrow">ARQUIVO RECEBIDO</span>
                <h2>Seu edital está pronto para análise.</h2>
                <p>A análise identifica informações centrais, datas importantes e documentos exigidos.</p>
                <button class="btn btn-primary" type="button" [disabled]="starting()" (click)="start()">
                  {{ starting() ? 'Iniciando…' : 'Analisar edital' }}
                </button>
              </div>
            </div>
          }
          @case ('error') {
            <div class="status-panel status-panel-error">
              <div class="status-panel-icon error-icon" aria-hidden="true">!</div>
              <div class="status-panel-copy">
                <span class="eyebrow">PRECISAMOS TENTAR NOVAMENTE</span>
                <h2>A análise não foi concluída.</h2>
                <p>Pode ter sido um limite temporário da IA ou um PDF sem texto selecionável. Tentar novamente reaproveita o que já foi feito.</p>
                <button class="btn btn-primary" type="button" [disabled]="starting()" (click)="start()">
                  {{ starting() ? 'Tentando…' : 'Tentar novamente' }}
                </button>
              </div>
            </div>
          }
          @case ('completed') {
            <nav class="detail-tabs" role="tablist" aria-label="Seções do edital">
              @for (t of tabs; track t.id) {
                <button class="detail-tab" role="tab" type="button" [attr.aria-selected]="tab() === t.id"
                        (click)="tab.set(t.id)">
                  @switch (t.id) {
                    @case ('resumo') { <span aria-hidden="true">▤</span> }
                    @case ('prazos') { <span aria-hidden="true">◷</span> }
                    @case ('checklist') { <span aria-hidden="true">☷</span> }
                    @case ('assistente') { <span aria-hidden="true">✧</span> }
                  }
                  {{ t.label }}
                </button>
              }
            </nav>

            @switch (tab()) {
              @case ('resumo') {
                @if (analysis(); as a) {
                  <div class="detail-content-grid">
                    <div class="detail-main-column">
                      <section class="card content-card">
                        <div class="section-heading">
                          <span class="section-icon">✦</span>
                          <div><span class="eyebrow">VISÃO GERAL</span><h2>Resumo do edital</h2></div>
                        </div>
                        <p class="summary-copy">{{ a.summary }}</p>
                        @if (a.objective) {
                          <div class="objective-box">
                            <strong>Objetivo do edital</strong>
                            <p>{{ a.objective }}</p>
                          </div>
                        }
                      </section>

                      @if (a.stages.length) {
                        <section class="card content-card">
                          <div class="section-heading">
                            <span class="section-icon section-icon-soft">↗</span>
                            <div><span class="eyebrow">COMO FUNCIONA</span><h2>Etapas do processo</h2></div>
                          </div>
                          <div class="timeline-list">
                            @for (s of a.stages; track $index) {
                              <div class="timeline-item">
                                <span class="timeline-marker">{{ $index + 1 }}</span>
                                <div class="timeline-body">
                                  <div class="row-top"><b>{{ s.name }}</b>@if (s.source_page) { <span class="chip">pág. {{ s.source_page }}</span> }</div>
                                  <p>{{ s.description }}</p>
                                  @if (s.deadline) { <small>Prazo: {{ s.deadline }}</small> }
                                </div>
                              </div>
                            }
                          </div>
                        </section>
                      }
                    </div>

                    <aside class="detail-side-column">
                      @if (a.eligibility_criteria.length) {
                        <section class="card content-card">
                          <div class="section-heading">
                            <span class="section-icon section-icon-green">✓</span>
                            <div><span class="eyebrow">PARTICIPAÇÃO</span><h2>Quem pode participar</h2></div>
                          </div>
                          <ul class="bullets eligibility-list">
                            @for (c of a.eligibility_criteria; track $index) { <li>{{ c }}</li> }
                          </ul>
                        </section>
                      }

                      @if (a.important_information.length) {
                        <section class="card content-card attention-card">
                          <div class="section-heading">
                            <span class="section-icon section-icon-amber">!</span>
                            <div><span class="eyebrow">LEIA COM ATENÇÃO</span><h2>Pontos importantes</h2></div>
                          </div>
                          <ul class="bullets">
                            @for (i of a.important_information; track $index) { <li>{{ i }}</li> }
                          </ul>
                        </section>
                      }
                    </aside>
                  </div>
                } @else if (!error()) {
                  <div class="loading-state"><span class="loading-spinner"></span> Carregando análise…</div>
                }
              }

              @case ('prazos') {
                @if (analysis(); as a) {
                  <div class="detail-content-grid">
                    <section class="card content-card">
                      <div class="section-heading">
                        <span class="section-icon section-icon-amber">◷</span>
                        <div><span class="eyebrow">CALENDÁRIO</span><h2>Datas importantes</h2></div>
                      </div>
                      @if (!a.important_dates.length) {
                        <p class="muted">Nenhuma data foi encontrada no edital.</p>
                      }
                      @for (x of a.important_dates; track $index) {
                        <div class="row-item">
                          <div class="row-top"><b>{{ x.event }}</b>@if (x.source_page) { <span class="chip">pág. {{ x.source_page }}</span> }</div>
                          <div class="deadline-value">{{ x.date || 'Data não informada' }}</div>
                          @if (x.details) { <div class="small muted">{{ x.details }}</div> }
                        </div>
                      }
                    </section>

                    <section class="card content-card">
                      <div class="section-heading">
                        <span class="section-icon section-icon-blue">▤</span>
                        <div><span class="eyebrow">DOCUMENTAÇÃO</span><h2>Documentos exigidos</h2></div>
                      </div>
                      @if (!a.required_documents.length) {
                        <p class="muted">Nenhum documento foi encontrado no edital.</p>
                      }
                      @for (r of a.required_documents; track $index) {
                        <div class="row-item">
                          <div class="row-top"><span>{{ r.description }}</span>@if (r.source_page) { <span class="chip">pág. {{ r.source_page }}</span> }</div>
                          @if (r.category) { <span class="small muted">{{ r.category }}</span> }
                        </div>
                      }
                    </section>
                  </div>
                }
              }

              @case ('checklist') {
                <app-checklist [documentId]="d.id" />
              }

              @case ('assistente') {
                <app-assistant [documentId]="d.id" />
              }
            }
          }
        }
      } @else if (error()) {
        <div class="msg msg-error" role="alert">{{ error() }}</div>
      } @else {
        <div class="loading-state"><span class="loading-spinner"></span> Carregando edital…</div>
      }
    </section>
  `,
})
export class DocumentDetailPage implements OnInit {
  /** Vem da rota /editais/:id (withComponentInputBinding). */
  readonly id = input.required<string>();

  private readonly api = inject(ApiService);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly tabs: { id: Tab; label: string }[] = [
    { id: 'resumo', label: 'Resumo' },
    { id: 'prazos', label: 'Prazos e documentos' },
    { id: 'checklist', label: 'Checklist' },
    { id: 'assistente', label: 'Assistente IA' },
  ];

  protected readonly doc = signal<Doc | null>(null);
  protected readonly analysis = signal<Analysis | null>(null);
  protected readonly tab = signal<Tab>('resumo');
  protected readonly error = signal('');
  protected readonly starting = signal(false);

  protected label(status: string): string {
    return STATUS_LABEL[status] ?? status;
  }

  ngOnInit(): void {
    this.refresh();

    const timer = setInterval(() => {
      if (this.doc()?.processing_status === 'processing') this.refresh();
    }, 5000);
    this.destroyRef.onDestroy(() => clearInterval(timer));
  }

  private refresh(): void {
    this.api.getDocument(this.id()).subscribe({
      next: (d) => {
        const wasCompleted = this.doc()?.processing_status === 'completed';
        this.doc.set(d);
        if (d.processing_status === 'completed' && !wasCompleted) this.loadAnalysis();
        if (d.processing_status === 'completed' && !this.analysis()) this.loadAnalysis();
      },
      error: (e) => this.error.set(errorMessage(e, 'Edital não encontrado.')),
    });
  }

  private loadAnalysis(): void {
    this.api.getAnalysis(this.id()).subscribe({
      next: (r) => this.analysis.set(r.analysis),
      error: (e) => this.error.set(errorMessage(e)),
    });
  }

  protected start(): void {
    this.error.set('');
    this.starting.set(true);
    this.api.analyze(this.id()).subscribe({
      next: () => {
        this.starting.set(false);
        this.refresh();
      },
      error: (e) => {
        this.starting.set(false);
        this.error.set(errorMessage(e));
      },
    });
  }
}
