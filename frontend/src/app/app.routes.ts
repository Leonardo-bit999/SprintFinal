import { Routes } from '@angular/router';

import { authGuard } from './core/auth.guard';

export const routes: Routes = [
  {
    path: 'entrar',
    title: 'Entrar · Edital Inteligente',
    loadComponent: () => import('./pages/login').then((m) => m.LoginPage),
  },
  {
    path: '',
    pathMatch: 'full',
    title: 'Meus editais · Edital Inteligente',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/documents').then((m) => m.DocumentsPage),
  },
  {
    path: 'editais/:id',
    title: 'Edital · Edital Inteligente',
    canActivate: [authGuard],
    loadComponent: () => import('./pages/document-detail').then((m) => m.DocumentDetailPage),
  },
  { path: '**', redirectTo: '' },
];
