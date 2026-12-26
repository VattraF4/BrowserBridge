(function(r){var B=r.BB;["mistral","deepseek","kimi","zai","qwen"].forEach(function(n){B.adapters[n]=function(){return B.adapters.factory(n,B.selectors[n]);};});})(globalThis);
