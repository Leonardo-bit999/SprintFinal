import { DatePipe } from '@angular/common';
import { Component, DestroyRef, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService } from '../core/api.service';
import { DashboardSummary, Doc } from '../core/models';
import { STATUS_LABEL, errorMessage } from '../core/util';

@Component({
  selector: 'app-documents',
  imports: [RouterLink, DatePipe],
  template: `
    <h1>Meus editais</h1>

    @if (summary(); as s) {
      <div class="grid-stats">
        <div class="stat"><b>{{ s.stats.total_documents }}</b><span>Editais</span></div>
        <div class="stat"><b>{{ s.stats.completed_documents }}</b><span>Analisados</span></div>
        <div class="stat"><b>{{ s.stats.pending_tasks }}</b><span>Tarefas pendentes</span></div>
        <div class="stat" [class.alert]="s.stats.overdue_tasks > 0">
          <b>{{ s.stats.overdue_tasks }}</b><span>Atrasadas</span>
        </div>
      </div>

      @if (s.upcoming_tasks.length) {
        <section class="card">
          <h2>Próximos prazos</h2>
          @for (t of s.upcoming_tasks; track t.id) {
            <div class="row-item">
              <div class="row-top">
                <a [routerLink]="['/editais', t.document_id]" class="doc-title">{{ t.title }}</a>
                <span class="chip">{{ t.due_date | date: 'dd/MM/yyyy' }}</span>
              </div>
              <span class="small muted">{{ t.document_title }}</span>
            </div>
          }
        </section>
      }
    }

    <section class="card">
      <h2>Enviar um edital</h2>
      <p class="muted small">PDF com texto selecionável, até 20 MB. PDFs escaneados não funcionam.</p>
      <input #file type="file" accept="application/pdf,.pdf" hidden
             (change)="upload(file)">
      <button class="btn" type="button" [disabled]="uploading()" (click)="file.click()">
        {{ uploading() ? 'Enviando…' : 'Escolher PDF' }}
      </button>
      @if (error()) {
        <div class="msg msg-error" role="alert" style="margin-top: 12px">{{ error() }}</div>
      }
    </section>

    <section class="card">
      <h2>Seus documentos</h2>
      @if (loading()) {
        <p class="muted">Carregando…</p>
      } @else if (!docs().length) {
        <p class="muted">Você ainda não enviou nenhum edital.</p>
      }
      @for (d of docs(); track d.id) {
        <div class="doc-item">
          <div>
            <div class="doc-head">
              <a class="doc-title" [routerLink]="['/editais', d.id]">{{ d.title }}</a>
            </div>
            <div class="small muted">
              {{ d.page_count ?? '?' }} páginas · enviado em {{ d.created_at | date: 'dd/MM/yyyy' }}
            </div>
          </div>
          <div class="actions">
            <span class="badge" [class]="'badge badge-' + d.processing_status">
              {{ label(d.processing_status) }}
            </span>
            <a class="btn btn-light btn-sm" [routerLink]="['/editais', d.id]">Abrir</a>
            <button class="btn btn-danger btn-sm" type="button"
                    [disabled]="d.processing_status === 'processing'"
                    (click)="remove(d)">Excluir</button>
          </div>
        </div>
      }
    </section>
  `,
})
export class DocumentsPage implements OnInit {
  private readonly api = inject(ApiService);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly docs = signal<Doc[]>([]);
  protected readonly summary = signal<DashboardSummary | null>(null);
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
