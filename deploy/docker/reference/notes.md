# Notes (備忘錄)

## Notes

- 改代碼后，需要重新build image  
  ![][image123]  
    
- run app & run container 是同時發生的  
  ![][image124]

| Linux/Docker (Path) Docker 容器內部運行的全部都是精簡版的 Linux 作業系統。在 Linux 的世界裡，宇宙的起點只有一個，就是 `/`。  所有的硬碟、所有的資料夾、所有的套件，通通都是掛載（Mount）在這棵大樹的某個樹枝底下： 絕對路徑： 只要是以 `/` 開頭的路徑，就是絕對路徑。它代表「從這棵大樹的最底部（地基）出發」。 例如： `/app`、`/var/lib/postgresql/data`、`/etc/nginx`。 |
| :---- |

| WORKDIR directories /: absolute path first line prefers to use absolute path (不可動搖) 後面的所有指令（`COPY`, `RUN`...）：通通乖乖使用相對路徑（例如 `COPY . .`），讓它們自動對齊 `WORKDIR` 的位置  Example ( /a/b/c) ![][image125] COPY ..  把我實體電腦（本機）目前目錄下的所有檔案，複製到 Docker 容器內部的工作目錄 （`/app`）裡。   |
| :---- |

- name of the Dockerfile would be Dockerfile (without extension)  
  ![][image126]

- Docker 引擎在你的實體電腦中劃出了一塊秘密基地，用來存放所有拉取（Pull）下來的官方 Image，以及你自己打包（Build）出來的 Image

- To Know the volumn exact path (for getting the 	)  
  ![][image127]  
    
- loading the environment variable to the yml file in CMD  
  ![][image128]  
  load for this case  
  ![][image129]  
    
    
- \[Volume Path\] Host vs Container  
  ![][image130]  
  ![][image131]  
  Left: Host path  
  Right: Container path  
    
    
    
    
- \[Volume Path 2\] services share different volume   
  ![][image132]  
    
    
- printenv to read all env inside linux

[image123]: ../images/image123.png
[image124]: ../images/image124.png
[image125]: ../images/image125.png
[image126]: ../images/image126.png
[image127]: ../images/image127.png
[image128]: ../images/image128.png
[image129]: ../images/image129.png
[image130]: ../images/image130.png
[image131]: ../images/image131.png
[image132]: ../images/image132.png
