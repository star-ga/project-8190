// Depth-limited BFS over a CSR graph.
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
// returns number of reached nodes excluding source; dist[] filled (-1 unreached), queue scratch size n
int64_t bfs(const int32_t *indptr, const int32_t *indices, int32_t n, int32_t src, int32_t maxd, int32_t *dist, int32_t *queue) {
    for (int32_t i = 0; i < n; i++) dist[i] = -1;
    int64_t head = 0, tail = 0; queue[tail++] = src; dist[src] = 0;
    while (head < tail) {
        int32_t u = queue[head++]; int32_t d = dist[u];
        if (d >= maxd) continue;
        for (int32_t e = indptr[u]; e < indptr[u+1]; e++) {
            int32_t v = indices[e];
            if (dist[v] < 0) { dist[v] = d + 1; queue[tail++] = v; }
        }
    }
    return tail - 1;
}
