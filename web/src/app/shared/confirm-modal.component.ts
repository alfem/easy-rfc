import { Component, EventEmitter, Input, Output } from '@angular/core';

/** Bootstrap-styled confirmation dialog (rendered with *ngIf, no JS needed). */
@Component({
  selector: 'app-confirm-modal',
  standalone: true,
  template: `
    <div class="modal d-block" tabindex="-1" style="background: rgba(0, 0, 0, 0.5);">
      <div class="modal-dialog modal-dialog-centered modal-sm">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">{{ title }}</h5>
            <button type="button" class="btn-close" (click)="cancelled.emit()" aria-label="Close"></button>
          </div>
          <div class="modal-body">{{ message }}</div>
          <div class="modal-footer">
            <button type="button" class="btn btn-secondary btn-sm" (click)="cancelled.emit()">Cancel</button>
            <button type="button" class="btn btn-danger btn-sm" (click)="confirmed.emit()">{{ confirmLabel }}</button>
          </div>
        </div>
      </div>
    </div>
  `,
})
export class ConfirmModalComponent {
  @Input() title = 'Confirm deletion';
  @Input() message = 'This action cannot be undone.';
  @Input() confirmLabel = 'Delete';
  @Output() confirmed = new EventEmitter<void>();
  @Output() cancelled = new EventEmitter<void>();
}
