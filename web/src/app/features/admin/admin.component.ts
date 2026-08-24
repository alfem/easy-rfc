import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { UsersComponent } from './users.component';
import { GroupsComponent } from './groups.component';
import { ReposComponent } from './repos.component';
import { AdminDocumentsComponent } from './admin-documents.component';
import { LdapComponent } from './ldap.component';

type TabKey = 'users' | 'groups' | 'repos' | 'documents' | 'ldap';

@Component({
  selector: 'app-admin',
  standalone: true,
  imports: [
    CommonModule,
    UsersComponent,
    GroupsComponent,
    ReposComponent,
    AdminDocumentsComponent,
    LdapComponent,
  ],
  template: `
    <div class="d-flex flex-column h-100">
      <ul class="nav nav-tabs px-3 pt-2 bg-white border-bottom">
        <li class="nav-item" *ngFor="let t of tabs">
          <button class="nav-link" [class.active]="tab === t.key" (click)="tab = t.key">
            {{ t.label }}
          </button>
        </li>
      </ul>
      <div class="flex-grow-1 overflow-auto p-4 bg-light">
        <app-users *ngIf="tab === 'users'"></app-users>
        <app-groups *ngIf="tab === 'groups'"></app-groups>
        <app-repos *ngIf="tab === 'repos'"></app-repos>
        <app-admin-documents *ngIf="tab === 'documents'"></app-admin-documents>
        <app-ldap *ngIf="tab === 'ldap'"></app-ldap>
      </div>
    </div>
  `,
})
export class AdminComponent {
  tab: TabKey = 'users';
  tabs: { key: TabKey; label: string }[] = [
    { key: 'users', label: 'Usuarios' },
    { key: 'groups', label: 'Grupos' },
    { key: 'repos', label: 'Repositorios' },
    { key: 'documents', label: 'Documentos' },
    { key: 'ldap', label: 'LDAP' },
  ];
}
