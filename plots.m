% Vector figures and booktabs rows from replay outputs. MATLAB R2025b.
if ~isfolder('figures'), mkdir('figures'); end
A = readtable('results/autofl.csv','TextType','string');
F = readtable('results/faultscape.csv','TextType','string');
L = readtable('results/folds.csv','TextType','string');
cols = [18 79 119;182 79 31;24 129 109;88 86 103]/255;
set(groot,'defaultAxesFontName','Helvetica','defaultAxesFontSize',10,...
    'defaultAxesBox','off','defaultFigureColor','w','defaultAxesTickDir','out');
newplotfig(400,270);
names = ["gpt3_results_R5" "llmtest_results" "ochiai" "dstar"];
styles = {'-o','--s','-.^',':d'};
fid = fopen('figures/four.tex','w');
labels = ["AutoFL" "Test-GPT" "Ochiai" "DStar"];
for i=1:4
    row = A(A.dataset=="bip" & A.model==names(i),:);
    y = row{1,5:9};
    plot(1:5,y,styles{i},'Color',cols(i,:),'LineWidth',1.55,...
        'MarkerSize',5,'MarkerFaceColor','w'); hold on
    fprintf(fid,'%s & %d & %d & %d & %d & %d %s\n',labels(i),y,'\\');
end
fclose(fid);
xticks(1:5); xlim([0.85 5.15]); ylim([30 245]); yticks(50:50:200);
ylabel('Bugs localized'); xlabel('Inspection budget k');
legend(labels,'Location','northoutside','NumColumns',2,'Box','off');
finish('methods');
newplotfig(410,244);
B = F(F.stage=="base" & F.project~="All",:);
R = F(F.stage=="merged" & F.project~="All",:);
v = R{:, [5 7 9]}-B{:, [5 7 9]};
h = bar(v,0.86,'EdgeColor','none');
for i=1:3, h(i).FaceColor=cols(i,:); end
xticks(1:6); xticklabels(B.project); xtickangle(0);
ylabel('Change in hits'); ylim([-7 15]); yticks(-5:5:15);
legend('Top-1','Top-3','Top-5','Location','northoutside','Orientation','horizontal','Box','off');
finish('projects');
newplotfig(400,235);
for i=1:3
    sizeName = ["350M","6B","16B"];
    S=L(L.dataset=="defects4j" & L.model==sizeName(i),:);
    plot(S.fold,S.hit5,styles{i},'Color',cols(i,:),'LineWidth',1.4,...
        'MarkerSize',5,'MarkerFaceColor','w'); hold on
end
xticks(0:9); xlim([-0.25 9.25]); ylim([0 115]); yticks(0:25:100)
xlabel('Fold index'); ylabel('Windows with a hit');
legend(sizeName,'Location','northoutside','Orientation','horizontal','Box','off');
finish('folds');
newplotfig(410,250);
for i=1:2
    datasets=["d4j","bip"];
    P=A(A.dataset==datasets(i) & startsWith(A.model,"gpt3_"),:);
    plot(1:5,P.hit1,styles{i},'Color',cols(i,:),'LineWidth',1.5,'MarkerFaceColor','w'); hold on
    plot(1:5,P.hit5,styles{i+2},'Color',cols(i,:),'LineWidth',1.5,'MarkerFaceColor','w');
end
xticks(1:5); xlim([0.85 5.15]); ylim([95 245]); yticks(100:25:225);
xlabel('Runs combined'); ylabel('Bugs localized');
legend('Java @1','Java @5','Python @1','Python @5','Location','northoutside','NumColumns',2,'Box','off');
finish('runs');
function newplotfig(w,h)
figure('Visible','off','Position',[80 80 w h]);
end
function finish(name)
ax=gca; ax.YGrid='on'; ax.GridAlpha=0.14; ax.LineWidth=0.75;
exportgraphics(gcf,['figures/' name '.pdf'],'ContentType','vector','BackgroundColor','white');
close(gcf)
end
