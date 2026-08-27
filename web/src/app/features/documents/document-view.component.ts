import { Component, ElementRef, OnInit, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { marked } from 'marked';
import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { Comment, DocumentDetail } from '../../core/models';
import { ConfirmModalComponent } from '../../shared/confirm-modal.component';

interface PendingLink {
  start: number;
  end: number;
  text: string;
}

@Component({
  selector: 'app-document-view',
  standalone: true,
  imports: [CommonModule, FormsModule, ConfirmModalComponent],
  templateUrl: './document-view.component.html',
})
export class DocumentViewComponent implements OnInit {
  @ViewChild('docEl') docEl!: ElementRef<HTMLElement>;

  document: DocumentDetail | null = null;
  comments: Comment[] = [];
  renderedHtml = '';
  zoom = 1;
  loading = true;

  newCommentBody = '';
  pendingLink: PendingLink | null = null;
  replyingTo: number | null = null;
  replyBody = '';
  showReportModal = false;
  deleteTarget: Comment | null = null;

  constructor(
    private route: ActivatedRoute,
    private api: ApiService,
    public auth: AuthService,
  ) {}

  ngOnInit(): void {
    const id = Number(this.route.snapshot.paramMap.get('id'));
    this.api.getDocument(id).subscribe({
      next: (doc) => {
        this.document = doc;
        this.renderedHtml = marked.parse(doc.content, { async: false }) as string;
        this.loading = false;
        this.loadComments();
      },
      error: () => (this.loading = false),
    });
  }

  loadComments(): void {
    if (!this.document) return;
    this.api.listComments(this.document.id).subscribe((cs) => {
      this.comments = cs;
      setTimeout(() => this.applyLinks());
    });
  }

  // ---- Download / report ----
  download(): void {
    if (!this.document) return;
    this.api
      .downloadDocument(this.document.id)
      .subscribe((blob) => this.saveBlob(blob, `${this.baseName()}.md`));
  }

  openReportModal(): void {
    this.showReportModal = true;
  }

  downloadReport(includeComments: boolean): void {
    if (!this.document) return;
    this.showReportModal = false;
    this.api
      .getReport(this.document.id, includeComments)
      .subscribe((blob) => this.saveBlob(blob, `${this.baseName()}.pdf`));
  }

  private baseName(): string {
    return (this.document?.title || 'document').replace(/\.(md|markdown|pdf)$/i, '');
  }

  private saveBlob(blob: Blob, filename: string): void {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  // ---- Text selection and linking ----
  onMouseUp(): void {
    const sel = window.getSelection();
    if (!sel || sel.isCollapsed || !this.docEl) return;
    const range = sel.getRangeAt(0);
    const container = this.docEl.nativeElement;
    if (!container.contains(range.startContainer) || !container.contains(range.endContainer)) {
      return;
    }
    const text = sel.toString().trim();
    if (!text) {
      this.clearLink();
      return;
    }
    const start = this.textOffset(range.startContainer, range.startOffset);
    const end = this.textOffset(range.endContainer, range.endOffset);
    this.clearPendingHighlight();
    this.pendingLink = { start, end, text };
    this.wrapRange(start, end, 'pending-link');
    sel.removeAllRanges();
  }

  /** Offset (in rendered-text characters) of a node+offset. */
  textOffset(node: Node, offset: number): number {
    const container = this.docEl.nativeElement;
    let total = 0;
    const walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT);
    let current: Node | null;
    while ((current = walker.nextNode())) {
      if (current === node) {
        return total + offset;
      }
      total += current.textContent?.length ?? 0;
    }
    return total;
  }

  clearLink(): void {
    this.pendingLink = null;
    this.clearPendingHighlight();
  }

  clearPendingHighlight(): void {
    if (!this.docEl) return;
    this.docEl.nativeElement.querySelectorAll('mark.pending-link').forEach((el) => {
      const parent = el.parentNode;
      if (!parent) return;
      while (el.firstChild) parent.insertBefore(el.firstChild, el);
      parent.removeChild(el);
    });
  }

  // ---- Comments ----
  submitComment(): void {
    if (!this.document || !this.newCommentBody.trim()) return;
    const link = this.pendingLink;
    this.api
      .addComment(
        this.document.id,
        this.newCommentBody.trim(),
        link ? { start: link.start, end: link.end, text: link.text } : undefined,
      )
      .subscribe(() => {
        this.newCommentBody = '';
        this.pendingLink = null;
        this.clearPendingHighlight();
        this.loadComments();
      });
  }

  startReply(id: number): void {
    this.replyingTo = id;
    this.replyBody = '';
  }

  cancelReply(): void {
    this.replyingTo = null;
    this.replyBody = '';
  }

  submitReply(parentId: number): void {
    if (!this.replyBody.trim()) return;
    this.api.reply(parentId, this.replyBody.trim()).subscribe(() => {
      this.cancelReply();
      this.loadComments();
    });
  }

  confirmDelete(): void {
    const target = this.deleteTarget;
    if (!target) return;
    this.api.deleteComment(target.id).subscribe(() => {
      this.deleteTarget = null;
      this.loadComments();
    });
  }

  canDelete(c: Comment): boolean {
    return this.auth.isAdmin || c.author_id === this.auth.currentUser?.id;
  }

  topLevelComments(): Comment[] {
    return this.comments
      .filter((c) => c.parent_id === null)
      .sort((a, b) => {
        if (a.link_start !== null && b.link_start !== null) {
          return a.link_start - b.link_start;
        }
        if (a.link_start !== null) return -1;
        if (b.link_start !== null) return 1;
        return a.created_at.localeCompare(b.created_at);
      });
  }

  replies(parentId: number): Comment[] {
    return this.comments.filter((c) => c.parent_id === parentId);
  }

  /** Number (1..N) that links a comment to its mark in the text. */
  linkNumber(c: Comment): number {
    const linked = this.comments
      .filter((x) => x.parent_id === null && x.link_start !== null)
      .sort((a, b) => (a.link_start ?? 0) - (b.link_start ?? 0));
    return linked.findIndex((x) => x.id === c.id) + 1;
  }

  scrollToLink(id: number): void {
    if (!this.docEl) return;
    const marks = this.docEl.nativeElement.querySelectorAll(`mark[data-link="${id}"]`);
    if (marks.length) {
      (marks[0] as HTMLElement).scrollIntoView({ behavior: 'smooth', block: 'center' });
      marks.forEach((m) => m.classList.add('active'));
      setTimeout(() => marks.forEach((m) => m.classList.remove('active')), 1500);
    }
  }

  /** Click on the document: if on a mark/link, highlights its comment. */
  onDocClick(event: Event): void {
    const target = event.target as HTMLElement;
    const el = target.closest('mark[data-link]') || target.closest('sup[data-ref]');
    if (!el) return;
    const id = el.getAttribute('data-link') || el.getAttribute('data-ref');
    if (id) this.highlightComment(Number(id));
  }

  highlightComment(id: number): void {
    const el = document.getElementById(`comment-${id}`);
    if (!el) return;
    el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    el.classList.add('highlight-comment');
    setTimeout(() => el.classList.remove('highlight-comment'), 1500);
  }

  // ---- Zoom ----
  zoomIn(): void {
    this.zoom = Math.min(2, +(this.zoom + 0.1).toFixed(1));
  }

  zoomOut(): void {
    this.zoom = Math.max(0.7, +(this.zoom - 0.1).toFixed(1));
  }

  // ---- Link highlighting ----
  applyLinks(): void {
    if (!this.docEl) return;
    const container = this.docEl.nativeElement;
    // Remove previous highlights and references.
    container.querySelectorAll('mark[data-link], sup.link-ref').forEach((el) => {
      if (el.tagName === 'SUP') {
        el.remove();
        return;
      }
      const parent = el.parentNode;
      if (!parent) return;
      while (el.firstChild) parent.insertBefore(el.firstChild, el);
      parent.removeChild(el);
    });

    const linked = this.comments
      .filter((c) => c.link_start !== null && c.link_end !== null)
      .sort((a, b) => (a.link_start ?? 0) - (b.link_start ?? 0));

    // Wrap from highest to lowest offset so positions don't shift.
    for (const c of [...linked].reverse()) {
      const marks = this.wrapRange(c.link_start ?? 0, c.link_end ?? 0, 'link-mark', {
        'data-link': String(c.id),
      });
      const last = marks[marks.length - 1];
      if (last) {
        const sup = document.createElement('sup');
        sup.className = 'link-ref';
        sup.textContent = String(this.linkNumber(c));
        sup.setAttribute('data-ref', String(c.id));
        last.after(sup);
      }
    }
  }

  /** Wraps [start, end) in <mark class=className>. Returns the created marks. */
  wrapRange(start: number, end: number, className: string, attrs?: Record<string, string>): HTMLElement[] {
    const created: HTMLElement[] = [];
    if (start >= end || !this.docEl) return created;
    const textNodes = this.collectTextNodes(this.docEl.nativeElement);
    let pos = 0;
    for (const node of textNodes) {
      const len = node.textContent?.length ?? 0;
      const nodeStart = pos;
      const nodeEnd = pos + len;
      if (nodeEnd > start && nodeStart < end) {
        const localStart = Math.max(0, start - nodeStart);
        const localEnd = Math.min(len, end - nodeStart);
        const mark = document.createElement('mark');
        mark.className = className;
        if (attrs) {
          for (const [k, v] of Object.entries(attrs)) mark.setAttribute(k, v);
        }
        const range = document.createRange();
        range.setStart(node, localStart);
        range.setEnd(node, localEnd);
        try {
          range.surroundContents(mark);
          created.push(mark);
        } catch {
          // Ignore rare overlaps between links.
        }
      }
      pos = nodeEnd;
    }
    return created;
  }

  collectTextNodes(root: Node): Text[] {
    const out: Text[] = [];
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let n: Node | null;
    while ((n = walker.nextNode())) out.push(n as Text);
    return out;
  }
}
