import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

const posts = defineCollection({
  loader: glob({ pattern: '**/*.{md,mdx}', base: './src/content/posts' }),
  schema: z.object({
    title: z.string(),
    date: z.coerce.date(),
    lastmod: z.coerce.date().optional(),
    author: z.string().default('LiuWhite'),
    tags: z.array(z.string()).default([]),
    categories: z.array(z.string()).default(['随笔']),
    description: z.string().optional(),
    weight: z.number().optional(),
    draft: z.boolean().default(false),
    showToc: z.boolean().default(true),
    TocOpen: z.boolean().default(false),
  }),
});

export const collections = { posts };
