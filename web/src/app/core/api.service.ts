import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { Comment, DocumentDetail, DocumentSummary, Group, Repo, User } from './models';

export const API_URL = 'http://localhost:8000';

@Injectable({ providedIn: 'root' })
export class ApiService {
  constructor(private http: HttpClient) {}

  me(): Observable<User> {
    return this.http.get<User>(`${API_URL}/auth/me`);
  }

  // Documentos
  listDocuments(): Observable<DocumentSummary[]> {
    return this.http.get<DocumentSummary[]>(`${API_URL}/documents`);
  }

  getDocument(id: number): Observable<DocumentDetail> {
    return this.http.get<DocumentDetail>(`${API_URL}/documents/${id}`);
  }

  downloadDocument(id: number): Observable<Blob> {
    return this.http.get(`${API_URL}/documents/${id}/download`, { responseType: 'blob' });
  }

  getReport(id: number, includeComments = true): Observable<Blob> {
    return this.http.get(`${API_URL}/documents/${id}/report`, {
      params: { include_comments: String(includeComments) },
      responseType: 'blob',
    });
  }

  uploadDocument(title: string, file: File): Observable<DocumentDetail> {
    const fd = new FormData();
    fd.append('title', title);
    fd.append('file', file);
    return this.http.post<DocumentDetail>(`${API_URL}/documents/upload`, fd);
  }

  createDocumentFromRepo(repoId: number, sourcePath: string, title?: string): Observable<DocumentDetail> {
    return this.http.post<DocumentDetail>(`${API_URL}/documents/from-repo`, {
      repo_id: repoId,
      source_path: sourcePath,
      title: title || null,
    });
  }

  assignDocument(id: number, groupId: number | null, deadline: string | null): Observable<DocumentDetail> {
    return this.http.post<DocumentDetail>(`${API_URL}/documents/${id}/assign`, {
      group_id: groupId,
      deadline,
    });
  }

  closeDocument(id: number): Observable<DocumentDetail> {
    return this.http.post<DocumentDetail>(`${API_URL}/documents/${id}/close`, {});
  }

  reopenDocument(id: number): Observable<DocumentDetail> {
    return this.http.post<DocumentDetail>(`${API_URL}/documents/${id}/reopen`, {});
  }

  deleteDocument(id: number): Observable<void> {
    return this.http.delete<void>(`${API_URL}/documents/${id}`);
  }

  // Comentarios
  listComments(docId: number): Observable<Comment[]> {
    return this.http.get<Comment[]>(`${API_URL}/documents/${docId}/comments`);
  }

  addComment(docId: number, body: string, anchor?: { start: number; end: number; text: string }): Observable<Comment> {
    return this.http.post<Comment>(`${API_URL}/documents/${docId}/comments`, {
      body,
      anchor_start: anchor?.start ?? null,
      anchor_end: anchor?.end ?? null,
      anchor_text: anchor?.text ?? null,
    });
  }

  reply(commentId: number, body: string): Observable<Comment> {
    return this.http.post<Comment>(`${API_URL}/comments/${commentId}/reply`, { body });
  }

  deleteComment(commentId: number): Observable<void> {
    return this.http.delete<void>(`${API_URL}/comments/${commentId}`);
  }

  // Usuarios (admin)
  listUsers(): Observable<User[]> {
    return this.http.get<User[]>(`${API_URL}/users`);
  }

  createUser(data: { username: string; email: string; password: string; is_admin: boolean; source?: string }): Observable<User> {
    return this.http.post<User>(`${API_URL}/users`, data);
  }

  deleteUser(id: number): Observable<void> {
    return this.http.delete<void>(`${API_URL}/users/${id}`);
  }

  // Grupos (admin)
  listGroups(): Observable<Group[]> {
    return this.http.get<Group[]>(`${API_URL}/groups`);
  }

  createGroup(data: { name: string; description: string }): Observable<Group> {
    return this.http.post<Group>(`${API_URL}/groups`, data);
  }

  deleteGroup(id: number): Observable<void> {
    return this.http.delete<void>(`${API_URL}/groups/${id}`);
  }

  setMembers(groupId: number, memberIds: number[]): Observable<Group> {
    return this.http.put<Group>(`${API_URL}/groups/${groupId}/members`, { member_ids: memberIds });
  }

  // Repos (admin)
  listRepos(): Observable<Repo[]> {
    return this.http.get<Repo[]>(`${API_URL}/repos`);
  }

  createRepo(data: { name: string; url: string; username: string; credential: string }): Observable<Repo> {
    return this.http.post<Repo>(`${API_URL}/repos`, data);
  }

  deleteRepo(id: number): Observable<void> {
    return this.http.delete<void>(`${API_URL}/repos/${id}`);
  }

  syncRepo(id: number): Observable<Repo> {
    return this.http.post<Repo>(`${API_URL}/repos/${id}/sync`, {});
  }

  // LDAP (admin)
  getLdapSettings(): Observable<Record<string, string>> {
    return this.http.get<Record<string, string>>(`${API_URL}/ldap/settings`);
  }

  updateLdapSettings(data: Record<string, string>): Observable<Record<string, string>> {
    return this.http.put<Record<string, string>>(`${API_URL}/ldap/settings`, data);
  }
}
