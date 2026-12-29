import { DatePipe } from '@angular/common';
import { Component, OnInit, computed, inject, input, signal } from '@angular/core';

import { ApiService } from '../core/api.service';
import { TaskItem } from '../core/models';
import { errorMessage } from '../core/util';

@Component({
  selector: 'app-checklist',
  imports: [DatePipe],
  template: `
    @if (loading()) {
      <p class="muted">Carregando…</p>
    } @else if (!tasks().length) {
      <div class="card">
        <p>O checklist transforma os documentos exigidos e os prazos do edital em tarefas.</p>
        <button class="btn" type="button" [disabled]="busy()" (click)="generate()">
          {{ busy() ? 'Gerando…' : 'Gerar checklist' }}
        </button>
      </div>
    } @else {
      <div class="card">
        <p class="small muted">
          {{ done() }} de {{ tasks().length }} concluídas. Datas só aparecem quando o edital traz o
          dia completo; as demais ficam sem data.
        </p>
        @for (t of tasks(); track t.id) {
          <div class="task" [class.done]="t.status === 'completed'">
            <input type="checkbox" [checked]="t.status === 'completed'"
                   [attr.aria-label]="'Concluir: ' + t.title"
                   (change)="toggle(t)">
            <div class="task-body">
              <div class="task-title">{{ t.title }}</div>
              <div class="small muted">
                @if (t.due_date) {
                  <span [class.late]="isLate(t)">{{ t.due_date | date: 'dd/MM/yyyy' }}</span>
                }
                @if (t.source_page) { <span class="chip">pág. {{ t.source_page }}</span> }
              </div>
              @if (t.description) {
                <div class="small muted" style="white-space: pre-wrap">{{ t.description }}</div>
              }
            </div>
            <button class="btn btn-danger btn-sm" type="button" (click)="discard(t)">Descartar</button>
          </div>
        }
        <button class="btn btn-light btn-sm" type="button" [disabled]="busy()" (click)="generate()">
          Atualizar a partir do edital
        </button>
      </div>
    }
    @if (error()) {
      <div class="msg msg-error" role="alert">{{ error() }}</div>
    }
  `,
})
export class ChecklistComponent implements OnInit {
  readonly documentId = input.required<string>();

  private readonly api = inject(ApiService);
  protected readonly tasks = signal<TaskItem[]>([]);
  protected readonly loading = signal(true);
  protected readonly busy = signal(false);
  protected readonly error = signal('');
  protected readonly done = computed(
    () => this.tasks().filter((t) => t.status === 'completed').length,
  );

  ngOnInit(): void {
    this.api.listTasks(this.documentId()).subscribe({
      next: (tasks) => {
        this.tasks.set(tasks);
        this.loading.set(false);
      },
      error: (e) => {
        this.loading.set(false);
        this.error.set(errorMessage(e));
      },
    });
  }

  protected isLate(t: TaskItem): boolean {
    return t.status === 'pending' && !!t.due_date && new Date(t.due_date) < new Date();
  }

  protected generate(): void {
    this.busy.set(true);
    this.error.set('');
    this.api.generateTasks(this.documentId()).subscribe({
      next: (res) => {
        this.tasks.set(res.tasks);
        this.busy.set(false);
      },
      error: (e) => {
        this.busy.set(false);
        this.error.set(errorMessage(e));
      },
    });
  }

  protected toggle(task: TaskItem): void {
    const status = task.status === 'completed' ? 'pending' : 'completed';
    this.api.setTaskStatus(task.id, status).subscribe({
      next: (updated) =>
        this.tasks.update((list) => list.map((t) => (t.id === updated.id ? updated : t))),
      error: (e) => {
        this.error.set(errorMessage(e));
        this.tasks.update((list) => [...list]); // desfaz a marcação visual
      },
    });
  }

  protected discard(task: TaskItem): void {
    this.api.deleteTask(task.id).subscribe({
      next: () => this.tasks.update((list) => list.filter((t) => t.id !== task.id)),
      error: (e) => this.error.set(errorMessage(e)),
    });
  }
}
