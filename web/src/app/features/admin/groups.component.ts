import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../core/api.service';
import { Group, User } from '../../core/models';
import { ConfirmModalComponent } from '../../shared/confirm-modal.component';

@Component({
  selector: 'app-groups',
  standalone: true,
  imports: [CommonModule, FormsModule, ConfirmModalComponent],
  template: `
    <div class="mx-auto" style="max-width: 52rem;">
      <h2 class="h5 fw-semibold mb-3">Groups</h2>

      <form (ngSubmit)="add()" class="card card-body p-3 mb-3">
        <div class="row g-2 align-items-end">
          <div class="col">
            <label class="form-label small text-muted">Name</label>
            <input [(ngModel)]="name" name="name" class="form-control form-control-sm" />
          </div>
          <div class="col">
            <label class="form-label small text-muted">Description</label>
            <input [(ngModel)]="description" name="description" class="form-control form-control-sm" />
          </div>
          <div class="col-auto">
            <button type="submit" class="btn btn-primary btn-sm">Create group</button>
          </div>
        </div>
      </form>

      <div class="row g-3">
        <div class="col-md-5">
          <div class="list-group">
            <div
              *ngFor="let g of groups"
              class="list-group-item d-flex justify-content-between align-items-center"
              [class.active]="selectedGroupId === g.id"
              (click)="select(g)"
              style="cursor: pointer;"
            >
              <span>{{ g.name }}</span>
              <button (click)="$event.stopPropagation(); deleteTarget = g" class="btn btn-link btn-sm text-danger p-0">
                Delete
              </button>
            </div>
          </div>
        </div>

        <div class="col-md-7">
          <div *ngIf="selectedGroupId !== null" class="card card-body p-3">
            <h3 class="h6 fw-semibold mb-2">Members</h3>
            <div *ngFor="let u of users" class="form-check">
              <input
                class="form-check-input"
                type="checkbox"
                [checked]="memberCheck[u.id]"
                (change)="memberCheck[u.id] = $any($event.target).checked"
              />
              <label class="form-check-label">{{ u.username }}</label>
            </div>
            <button (click)="saveMembers()" class="btn btn-primary btn-sm mt-2">Save members</button>
          </div>
        </div>
      </div>

      <app-confirm-modal
        *ngIf="deleteTarget"
        title="Delete group"
        [message]="'Delete «' + deleteTarget.name + '»? This cannot be undone.'"
        (confirmed)="confirmDelete()"
        (cancelled)="deleteTarget = null"
      ></app-confirm-modal>
    </div>
  `,
})
export class GroupsComponent implements OnInit {
  groups: Group[] = [];
  users: User[] = [];
  name = '';
  description = '';
  selectedGroupId: number | null = null;
  memberCheck: { [userId: number]: boolean } = {};
  deleteTarget: Group | null = null;

  constructor(private api: ApiService) {}

  ngOnInit(): void {
    this.load();
    this.api.listUsers().subscribe((u) => (this.users = u));
  }

  load(): void {
    this.api.listGroups().subscribe((g) => (this.groups = g));
  }

  add(): void {
    if (!this.name.trim()) return;
    this.api.createGroup({ name: this.name.trim(), description: this.description.trim() }).subscribe(() => {
      this.name = this.description = '';
      this.load();
    });
  }

  confirmDelete(): void {
    const target = this.deleteTarget;
    if (!target) return;
    this.api.deleteGroup(target.id).subscribe(() => {
      this.deleteTarget = null;
      if (this.selectedGroupId === target.id) this.selectedGroupId = null;
      this.load();
    });
  }

  select(g: Group): void {
    this.selectedGroupId = g.id;
    this.memberCheck = {};
    for (const m of g.members) this.memberCheck[m.id] = true;
  }

  saveMembers(): void {
    if (this.selectedGroupId === null) return;
    const ids = Object.keys(this.memberCheck)
      .filter((k) => this.memberCheck[Number(k)])
      .map(Number);
    this.api.setMembers(this.selectedGroupId, ids).subscribe(() => this.load());
  }
}
