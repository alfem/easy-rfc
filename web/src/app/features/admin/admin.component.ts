import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router } from '@angular/router';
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
          <button class="nav-link" [class.active]="tab === t.key" (click)="selectTab(t.key)">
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
export class AdminComponent implements OnInit {
  tab: TabKey = 'users';
  tabs: { key: TabKey; label: string }[] = [
    { key: 'users', label: 'Users' },
    { key: 'groups', label: 'Groups' },
    { key: 'repos', label: 'Repositories' },
    { key: 'documents', label: 'Documents' },
    { key: 'ldap', label: 'LDAP' },
  ];

  constructor(
    private route: ActivatedRoute,
    private router: Router,
  ) {}

  ngOnInit(): void {
    // The tab lives in the URL so F5 (and back/forward) keeps it.
    this.route.queryParamMap.subscribe((params) => {
      const raw = params.get('tab');
      this.tab = this.tabs.some((t) => t.key === raw) ? (raw as TabKey) : 'users';
    });
  }

  selectTab(key: TabKey): void {
    this.router.navigate([], { queryParams: { tab: key } });
  }
}
