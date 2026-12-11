import { describe, expect, it } from 'vitest';
import { DATA_SOURCE, isApiDataSource } from './dataSource';

describe('dataSource', () => {
  it('usa API como fuente operativa por defecto', () => {
    expect(DATA_SOURCE).toBe('api');
    expect(isApiDataSource()).toBe(true);
  });
});
