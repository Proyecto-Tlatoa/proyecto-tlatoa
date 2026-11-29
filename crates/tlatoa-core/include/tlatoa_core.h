#ifndef TLATOA_CORE_H
#define TLATOA_CORE_H

#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

bool tlatoa_init(const char *db_path);
int tlatoa_total_records(void);
char *tlatoa_search_json(const char *query, int limit);
char *tlatoa_list_initial_json(int limit);
char *tlatoa_get_politico_json(const char *slug);
void tlatoa_free_string(char *ptr);

#ifdef __cplusplus
}
#endif

#endif /* TLATOA_CORE_H */
