// Generated from the backend OpenAPI schema by scripts/generate-api.mjs. Do not edit.
// Regenerate with `npm run api:generate` after changing a backend route or schema.

export interface paths {
  '/api/v1/apps': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * List Apps
     * @description Published apps; search, filters and sort combine with AND (FR-2 to FR-4).
     */
    get: operations['list_apps_api_v1_apps_get'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/v1/apps/{slug}': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * Get App
     * @description One app (FR-5). Non-published apps are 404 to everyone but their provider and admins.
     */
    get: operations['get_app_api_v1_apps__slug__get'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/v1/auth/github/callback': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * Github Callback
     * @description Finish sign-in: check the state, read the GitHub profile, start a session (FR-6).
     */
    get: operations['github_callback_api_v1_auth_github_callback_get'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/v1/auth/github/login': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * Github Login
     * @description Send the browser to GitHub, asking for no scopes, with a fresh state and PKCE (SEC-4).
     */
    get: operations['github_login_api_v1_auth_github_login_get'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/v1/auth/logout': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get?: never;
    put?: never;
    /**
     * Logout
     * @description End this browser's session and clear its cookie (FR-7).
     */
    post: operations['logout_api_v1_auth_logout_post'];
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/v1/categories': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * List Categories
     * @description Every category with its number of published apps (FR-14, FR-22).
     */
    get: operations['list_categories_api_v1_categories_get'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/v1/health': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * Health
     * @description Liveness check (SPEC.md §13.1). Does not touch the database.
     */
    get: operations['health_api_v1_health_get'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  '/api/v1/me': {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    /**
     * Get Me
     * @description Who is signed in, whether they are an admin, and their CSRF token (SEC-3).
     */
    get: operations['get_me_api_v1_me_get'];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
}
export type webhooks = Record<string, never>;
export interface components {
  schemas: {
    /**
     * AppDetail
     * @description The app detail page (FR-5). Non-published apps are only returned to their provider and
     *     to admins, so ``status`` and ``takedown_reason`` reach no one else (FR-12).
     */
    AppDetail: {
      category: components['schemas']['CategoryRef'];
      /** Description */
      description: string;
      /** Homepage Url */
      homepage_url: string | null;
      /** License */
      license: string;
      /**
       * Listing Kind
       * @enum {string}
       */
      listing_kind: 'community' | 'maintainer_verified';
      /** Name */
      name: string;
      /** Provider Handle */
      provider_handle: string | null;
      /** Published At */
      published_at: string | null;
      /** Repo Url */
      repo_url: string;
      /** Slug */
      slug: string;
      /**
       * Status
       * @enum {string}
       */
      status: 'draft' | 'published' | 'unpublished' | 'taken_down';
      /** Summary */
      summary: string;
      /** Tags */
      tags: string[];
      /** Takedown Reason */
      takedown_reason: string | null;
      /**
       * Updated At
       * Format: date-time
       */
      updated_at: string;
    };
    /** AppPage */
    AppPage: {
      /** Items */
      items: components['schemas']['AppSummary'][];
      /** Page */
      page: number;
      /** Page Size */
      page_size: number;
      /** Total */
      total: number;
    };
    /**
     * AppSummary
     * @description A marketplace card (FR-2, FR-18).
     */
    AppSummary: {
      category: components['schemas']['CategoryRef'];
      /**
       * Listing Kind
       * @enum {string}
       */
      listing_kind: 'community' | 'maintainer_verified';
      /** Name */
      name: string;
      /** Provider Handle */
      provider_handle: string | null;
      /** Published At */
      published_at: string | null;
      /** Slug */
      slug: string;
      /** Summary */
      summary: string;
      /** Tags */
      tags: string[];
    };
    /**
     * Category
     * @description FR-14: ``app_count`` counts published apps only.
     */
    Category: {
      /** App Count */
      app_count: number;
      /** Blurb */
      blurb: string;
      /** Id */
      id: string;
      /** Title */
      title: string;
    };
    /** CategoryRef */
    CategoryRef: {
      /** Id */
      id: string;
      /** Title */
      title: string;
    };
    /** HTTPValidationError */
    HTTPValidationError: {
      /** Detail */
      detail?: components['schemas']['ValidationError'][];
    };
    /** Health */
    Health: {
      /**
       * Status
       * @constant
       */
      status: 'ok';
    };
    /**
     * Me
     * @description ``GET /me``: who is signed in, their role, and the CSRF token for writes (SEC-3).
     */
    Me: {
      /** Csrf Token */
      csrf_token: string;
      /** Display Name */
      display_name: string | null;
      /** Handle */
      handle: string;
      /** Is Admin */
      is_admin: boolean;
    };
    /** ValidationError */
    ValidationError: {
      /** Context */
      ctx?: Record<string, never>;
      /** Input */
      input?: unknown;
      /** Location */
      loc: (string | number)[];
      /** Message */
      msg: string;
      /** Error Type */
      type: string;
    };
  };
  responses: never;
  parameters: never;
  requestBodies: never;
  headers: never;
  pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
  list_apps_api_v1_apps_get: {
    parameters: {
      query?: {
        /** @description Free-text search */
        q?: string | null;
        category?: string | null;
        /** @description Tech tag; repeat for several (all must match) */
        tag?: string[];
        sort?: 'newest' | 'name';
        page?: number;
        page_size?: number;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Successful Response */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['AppPage'];
        };
      };
      /** @description Validation Error */
      422: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['HTTPValidationError'];
        };
      };
    };
  };
  get_app_api_v1_apps__slug__get: {
    parameters: {
      query?: never;
      header?: never;
      path: {
        slug: string;
      };
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Successful Response */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['AppDetail'];
        };
      };
      /** @description No such app, or not visible */
      404: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
      /** @description Validation Error */
      422: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['HTTPValidationError'];
        };
      };
    };
  };
  github_callback_api_v1_auth_github_callback_get: {
    parameters: {
      query?: {
        code?: string | null;
        state?: string | null;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Successful Response */
      302: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
      /** @description Validation Error */
      422: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['HTTPValidationError'];
        };
      };
    };
  };
  github_login_api_v1_auth_github_login_get: {
    parameters: {
      query?: {
        next?: string | null;
      };
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Successful Response */
      302: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
      /** @description Validation Error */
      422: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['HTTPValidationError'];
        };
      };
      /** @description GitHub sign-in is not configured */
      503: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
    };
  };
  logout_api_v1_auth_logout_post: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Successful Response */
      204: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
    };
  };
  list_categories_api_v1_categories_get: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Successful Response */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['Category'][];
        };
      };
    };
  };
  health_api_v1_health_get: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Successful Response */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['Health'];
        };
      };
    };
  };
  get_me_api_v1_me_get: {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    requestBody?: never;
    responses: {
      /** @description Successful Response */
      200: {
        headers: {
          [name: string]: unknown;
        };
        content: {
          'application/json': components['schemas']['Me'];
        };
      };
      /** @description Not signed in */
      401: {
        headers: {
          [name: string]: unknown;
        };
        content?: never;
      };
    };
  };
}
