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
    <p><a routerLink="/">← Meus editais</a></p>

    @if (doc(); as d) {
      <div class="row-top" style="margin-bottom: 12px">
        <div>
          <h1>{{ analysis()?.document_title || d.title }}</h1>
          <span class="small muted">
            {{ d.original_filename }} · {{ d.page_count ?? '?' }} páginas · enviado em
            {{ d.created_at | date: 'dd/MM/yyyy' }}
          </span>
        </div>
        <span class="badge" [class]="'badge badge-' + d.processing_status">
          {{ label(d.processing_status) }}
        </span>
      </div>

      @if (error()) {
        <div class="msg msg-error" role="alert">{{ error() }}</div>
      }

      @switch (d.processing_status) {
        @case ('processing') {
          <div class="card">
            <h2>Analisando o edital…</h2>
            <p class="muted">
              Isso pode levar alguns minutos, principalmente em editais longos. Você pode sair desta
              página: a análise continua e esta tela atualiza sozinha.
            </p>
          </div>
        }
        @case ('pending') {
          <div class="card">
            <h2>Edital enviado</h2>
            <p class="muted">A análise ainda não foi iniciada.</p>
            <button class="btn" type="button" [disabled]="starting()" (click)="start()">
              Analisar agora
            </button>
          </div>
        }
        @case ('error') {
          <div class="card">
            <h2>A análise falhou</h2>
            <p class="muted">
              Pode ter sido um limite temporário da IA ou um PDF sem texto selecionável. Tentar de
              novo reaproveita o que já foi feito.
            </p>
            <button class="btn" type="button" [disabled]="starting()" (click)="start()">
              Tentar novamente
            </button>
          </div>
        }
        @case ('completed') {
          <div class="tabs" role="tablist">
            @for (t of tabs; track t.id) {
              <button class="tab" role="tab" type="button" [attr.aria-selected]="tab() === t.id"
                      (click)="tab.set(t.id)">{{ t.label }}</button>
            }
          </div>

          @switch (tab()) {
            @case ('resumo') {
              @if (analysis(); as a) {
                <section class="card">
                  <h2>Resumo</h2>
                  <p style="white-space: pre-wrap">{{ a.summary }}</p>
                  @if (a.objective) {
                    <h3>Objetivo</h3>
                    <p>{{ a.objective }}</p>
                  }
                </section>

                @if (a.eligibility_criteria.length) {
                  <section class="card">
                    <h2>Quem pode participar</h2>
                    <ul class="bullets">
                      @for (c of a.eligibility_criteria; track $index) { <li>{{ c }}</li> }
                    </ul>
                  </section>
                }

                @if (a.stages.length) {
                  <section class="card">
                    <h2>Etapas</h2>
                    @for (s of a.stages; track $index) {
                      <div class="row-item">
                        <div class="row-top">
                          <b>{{ s.name }}</b>
                          @if (s.source_page) { <span class="chip">pág. {{ s.source_page }}</span> }
                        </div>
                        <div class="small">{{ s.description }}</div>
                        @if (s.deadline) { <div class="small muted">Prazo: {{ s.deadline }}</div> }
                      </div>
                    }
                  </section>
                }

                @if (a.important_information.length) {
                  <section class="card">
                    <h2>Pontos de atenção</h2>
                    <ul class="bullets">
                      @for (i of a.important_information; track $index) { <li>{{ i }}</li> }
                    </ul>
                  </section>
                }
              } @else if (!error()) {
                <p class="muted">Carregando análise…</p>
              }
            }

            @case ('prazos') {
              @if (analysis(); as a) {
                <section class="card">
                  <h2>Datas importantes</h2>
                  @if (!a.important_dates.length) {
                    <p class="muted">Nenhuma data foi encontrada no edital.</p>
                  }
                  @for (x of a.important_dates; track $index) {
                    <div class="row-item">
                      <div class="row-top">
                        <b>{{ x.event }}</b>
                        @if (x.source_page) { <span class="chip">pág. {{ x.source_page }}</span> }
                      </div>
                      <div>{{ x.date || 'Data não informada' }}</div>
                      @if (x.details) { <div class="small muted">{{ x.details }}</div> }
                    </div>
                  }
                </section>

                <section class="card">
                  <h2>Documentos e requisitos</h2>
                  @if (!a.required_documents.length) {
                    <p class="muted">Nenhum item foi encontrado no edital.</p>
                  }
                  @for (r of a.required_documents; track $index) {
                    <div class="row-item">
                      <div class="row-top">
                        <span>{{ r.description }}</span>
                        @if (r.source_page) { <span class="chip">pág. {{ r.source_page }}</span> }
                      </div>
                      @if (r.category) { <span class="small muted">{{ r.category }}</span> }
                    </div>
                  }
                </section>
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
      <p class="muted">Carregando…</p>
    }
  `,
})
export class DocumentDetailPage implements OnInit {
  /** Vem da rota /editais/:id (withComponentInputBinding). */
  readonly id = input.required<string>();

  private readonly api = inject(ApiService);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly tabs: { id: Tab; label: string }[] = [
    { id: 'resumo', label: 'Resumo' },
    { id: 'prazos', label: 'Prazos' },
    { id: 'checklist', label: 'Checklist' },
    { id: 'assistente', label: 'Assistente' },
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
