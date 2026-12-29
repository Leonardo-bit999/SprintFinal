import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { APP_SETTINGS } from './config';
import {
  AnalysisResponse,
  ChatMessage,
  ChatSend,
  Conversation,
  DashboardSummary,
  Doc,
  TaskGeneration,
  TaskItem,
  User,
} from './models';

/** Todas as chamadas ao backend ficam aqui. */
@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);
  private readonly base = inject(APP_SETTINGS).apiUrl;

  private url(path: string): string {
    return `${this.base}${path}`;
  }

  // Conta
  register(name: string, email: string, password: string): Observable<User> {
    return this.http.post<User>(this.url('/auth/register'), { name, email, password });
  }

  /** O backend usa o formulário OAuth2: o e-mail vai no campo "username". */
  login(email: string, password: string): Observable<{ access_token: string }> {
    const body = new HttpParams().set('username', email).set('password', password);
    return this.http.post<{ access_token: string }>(this.url('/auth/login'), body.toString(), {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
  }

  me(): Observable<User> {
    return this.http.get<User>(this.url('/auth/me'));
  }

  // Documentos
  listDocuments(): Observable<Doc[]> {
    return this.http.get<Doc[]>(this.url('/documents/'));
  }

  getDocument(id: string): Observable<Doc> {
    return this.http.get<Doc>(this.url(`/documents/${id}`));
  }

  uploadDocument(file: File): Observable<Doc> {
    const form = new FormData();
    form.append('file', file);
    return this.http.post<Doc>(this.url('/documents/upload'), form);
  }

  analyze(id: string): Observable<unknown> {
    return this.http.post(this.url(`/documents/${id}/analyze`), {});
  }

  getAnalysis(id: string): Observable<AnalysisResponse> {
    return this.http.get<AnalysisResponse>(this.url(`/documents/${id}/analysis`));
  }

  deleteDocument(id: string): Observable<void> {
    return this.http.delete<void>(this.url(`/documents/${id}`));
  }

  // Checklist
  listTasks(documentId: string): Observable<TaskItem[]> {
    return this.http.get<TaskItem[]>(this.url(`/tasks/documents/${documentId}`));
  }

  generateTasks(documentId: string): Observable<TaskGeneration> {
    return this.http.post<TaskGeneration>(this.url(`/tasks/documents/${documentId}/generate`), {});
  }

  setTaskStatus(id: string, status: 'pending' | 'completed'): Observable<TaskItem> {
    return this.http.patch<TaskItem>(this.url(`/tasks/${id}`), { status });
  }

  deleteTask(id: string): Observable<void> {
    return this.http.delete<void>(this.url(`/tasks/${id}`));
  }

  dashboard(): Observable<DashboardSummary> {
    return this.http.get<DashboardSummary>(this.url('/dashboard/summary'));
  }

  // Chat
  listConversations(documentId: string): Observable<Conversation[]> {
    return this.http.get<Conversation[]>(this.url(`/chat/documents/${documentId}/conversations`));
  }

  createConversation(documentId: string): Observable<Conversation> {
    return this.http.post<Conversation>(
      this.url(`/chat/documents/${documentId}/conversations`),
      {},
    );
  }

  messages(conversationId: string): Observable<ChatMessage[]> {
    return this.http.get<ChatMessage[]>(this.url(`/chat/conversations/${conversationId}/messages`));
  }

  sendMessage(conversationId: string, content: string): Observable<ChatSend> {
    return this.http.post<ChatSend>(this.url(`/chat/conversations/${conversationId}/messages`), {
      content,
    });
  }
}
