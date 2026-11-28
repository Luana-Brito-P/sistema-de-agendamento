# Sistema de Agendamento

## Acesso ao sistema

Acesse a aplicação:
https://sistema-agendamento-xz8j.onrender.com

## Vídeo de demonstração
[Assistir ao vídeo no YouTube](https://youtu.be/Heq5fV40Hoc)
#### Description:
Demonstração do Sistema de Agendamento, desenvolvido como projeto final do curso CS50x, utilizando Python, Flask, SQLite, HTML, CSS e JavaScript.

## Documentação

O projeto possui um documento de Especificação de Requisitos de Software (SRS), contendo a descrição do sistema, seus requisitos funcionais e não funcionais, regras de negócio e protótipos das interfaces.

📄 [Acessar documento SRS](docs/SRS-Sistema-de-Agendamento.pdf)

## Equipe de elaboração

O desenvolvimento da documentação de requisitos (SRS) contou com a colaboração de:

- **Emilly Danielly Guedes da Silva** 
- **Ricardo Vieira Dias** 


## Introdução
Aplicação web desenvolvida como projeto final do CS50 para organizar o agendamento de atendimentos em uma clínica-escola.

O sistema centraliza o cadastro de pacientes, terapeutas, disponibilidades, consultórios e agendamentos recorrentes, permitindo que o administrador acompanhe as vagas e organize a agenda do semestre atual.

## Objetivo

O projeto foi criado para facilitar a organização da agenda e reduzir o trabalho manual de distribuir pacientes entre os horários disponíveis dos terapeutas.

O sistema é voltado à **gestão de agendamentos**. Não realiza diagnósticos, não substitui o acompanhamento dos profissionais e não registra conteúdo clínico das sessões.

## Funcionalidades

### Dashboard

- Exibe o total de pacientes cadastrados.
- Exibe a quantidade de pacientes com status de espera.
- Calcula as vagas restantes no semestre atual.
- Lista terapeutas que possuem disponibilidade cadastrada e ainda têm vagas no semestre atual.
- Oferece acesso rápido ao formulário de agendamento, com o terapeuta selecionado previamente.

### Pacientes

- Cadastro e edição de pacientes com nome, telefone, data de nascimento e observações.
- Listagem com status e terapeuta vinculado, quando houver.
- Pesquisa por nome ou telefone.
- Filtro por status.
- Atualização para o status de atendimento ao realizar um agendamento.
- Quando o último agendamento do paciente em determinado semestre é excluído, o paciente volta para a fila de espera e o vínculo com o terapeuta é removido. Se ainda houver outro agendamento no mesmo semestre, o status não é alterado por essa exclusão.

Os status são armazenados em inglês no banco de dados e apresentados em português na interface:

| Valor no banco | Texto na interface |
|---|---|
| `waiting` | Aguardando |
| `assigned` | Em atendimento |
| `finished` | Finalizado |

### Terapeutas

- Cadastro, edição e exclusão de terapeutas.
- Registro de telefone e quantidade de vagas solicitadas.
- Cadastro de uma ou mais disponibilidades por dia da semana.
- Pesquisa por nome ou telefone.
- Exibição das disponibilidades e das vagas restantes.
- Impede a exclusão de terapeutas que possuem agendamentos vinculados. Quando um terapeuta com agendamentos é excluído, os pacientes que estavam vinculados a ele permanecem cadastrados.

### Agendamentos

- Criação, edição e exclusão de agendamentos.
- Associação de paciente, terapeuta, consultório, dia da semana, horário, semestre e observações.
- Seleção dinâmica dos horários conforme o terapeuta e o dia escolhidos.
- Preenchimento prévio do dia, horário e consultório ao iniciar um agendamento a partir de um horário livre na Agenda.
- Verificação de disponibilidade e de conflitos envolvendo paciente, terapeuta e consultório.
- Controle da quantidade máxima de vagas por terapeuta no semestre.

Os horários de início disponíveis são organizados em intervalos de uma hora:

- **Segunda a sexta-feira:** das `08:00` às `19:00`.
- **Sábado:** das `08:00` às `11:00`.
- **Domingo:** não há agenda.

O horário final cadastrado na disponibilidade do terapeuta representa o último horário de início de atendimento. Por exemplo, uma disponibilidade de `14:00` a `18:00` permite inícios às 14h, 15h, 16h, 17h e 18h.

### Agenda

A agenda organiza os horários por dia da semana, hora e consultório, apresentando o paciente e o terapeuta quando existe um agendamento. Ela possui filtros combináveis por:

- dia da semana;
- terapeuta;
- consultório.

Também é possível iniciar um novo agendamento diretamente a partir de um horário livre.

### Configuração do semestre

- O semestre atual é armazenado na tabela `settings`, na configuração `current_semester`.
- A página **Configurações** permite alterar o semestre atual, por exemplo, de `2026.2` para `2027.1`.
- Novos agendamentos são registrados no semestre configurado.
- O Dashboard e a Agenda consideram o semestre atual.
- Alterar o semestre não exclui os agendamentos antigos. Eles permanecem no banco de dados, mas deixam de aparecer nas telas que exibem o semestre atual.
- A mudança de semestre não copia automaticamente os agendamentos anteriores para o novo período. O administrador decide quais pacientes serão agendados novamente.

## Regras de negócio

- Os agendamentos representam compromissos recorrentes por **dia da semana, horário e semestre**, e não uma consulta individual para cada data do calendário.
- Um terapeuta não pode ter dois agendamentos no mesmo dia, horário e semestre.
- Um paciente não pode ter dois agendamentos no mesmo dia, horário e semestre.
- Um consultório não pode ter dois agendamentos no mesmo dia, horário e semestre.
- O total de agendamentos de um terapeuta no semestre não pode ultrapassar a quantidade de vagas cadastrada para ele.
- A disponibilidade cadastrada determina em quais dias e horários um terapeuta pode atender; o agendamento ocupa um desses horários e um consultório.
- A exclusão de um agendamento verifica se ainda há outro agendamento do paciente no mesmo semestre antes de atualizar seu status.

## Tecnologias utilizadas

- **Python**
- **Flask**
- **SQLite**
- **CS50 SQL** (`cs50.SQL`)
- **Flask-Session**
- **HTML5**
- **CSS3**
- **JavaScript**
- **Bootstrap**
- **Jinja2**

## Estrutura principal

A estrutura simplificada do projeto é semelhante a esta:

```text
.
├── app.py
├── helpers.py
├── create_admin.py
├── scheduling.db
├── templates/
│   ├── layout.html
│   ├── dashboard.html
│   ├── patients.html
│   ├── new_patients.html
│   ├── therapists.html
│   ├── new_therapists.html
│   ├── edit_therapists.html
│   ├── appointments.html
│   ├── new_appointments.html
│   ├── edit_appointments.html
│   └── semester_settings.html
└── static/
    └── styles.css
```

Os nomes ou a quantidade de arquivos podem variar conforme a versão do projeto. O banco `scheduling.db` é criado e utilizado pela aplicação para armazenar os dados.

## Banco de dados

O projeto utiliza SQLite. As principais tabelas são:

- `users`: contas e hashes de senha;
- `patients`: dados de cadastro, status e vínculo com terapeuta;
- `therapists`: dados dos terapeutas e quantidade de vagas;
- `therapists_availability`: dias e horários de disponibilidade;
- `rooms`: consultórios;
- `appointments`: agendamentos e semestre associado;
- `settings`: configurações do sistema, incluindo o semestre atual.

As tabelas se relacionam por chaves estrangeiras. Durante o desenvolvimento, o esquema do banco foi atualizado. **Não apague `scheduling.db` para aplicar alterações de estrutura**, a menos que queira intencionalmente descartar os dados de desenvolvimento. Para alterações futuras, prefira uma migração que preserve os dados existentes.

## Como executar

1. Abra um terminal na pasta do projeto.
2. Instale as dependências necessárias, caso ainda não estejam disponíveis no ambiente:

   ```bash
   pip install Flask Flask-Session cs50
   ```

3. Inicie a aplicação:

   ```bash
   flask run
   ```

4. Abra no navegador o endereço local ou a URL encaminhada pelo ambiente de desenvolvimento, como o CS50 Codespaces.

O arquivo `scheduling.db` deve estar disponível na pasta do projeto. Se ele ainda não existir, a aplicação e os scripts de inicialização devem ser executados conforme configurados no projeto.

## Acesso de demonstração

Para testar a versão de demonstração do projeto:

- **Usuário:** `admin`
- **Senha:** `admin123`

Essas credenciais são destinadas apenas à avaliação e demonstração acadêmica. Não utilize essa senha em um ambiente real nem exponha dados de pacientes reais em uma demonstração pública.

O arquivo `create_admin.py` é um utilitário de desenvolvimento que pode ser mantido para criar ou recriar a conta administrativa de teste, conforme a implementação do script. Ele não é necessário para o uso diário quando a conta já existe no banco.

## Como utilizar

1. Entre com a conta administrativa.
2. Cadastre os pacientes que aguardam atendimento.
3. Cadastre os terapeutas, suas disponibilidades e a quantidade de vagas solicitadas.
4. Cadastre os consultórios utilizados pela clínica.
5. Use o Dashboard ou a Agenda para iniciar os agendamentos.
6. Pesquise pacientes e terapeutas e utilize os filtros da Agenda para encontrar horários.
7. Na página **Configurações**, confira ou altere o semestre atual quando necessário.

Ao iniciar um novo semestre, o administrador deve decidir quais atendimentos anteriores continuarão no novo período e realizar os novos agendamentos. O histórico dos semestres anteriores permanece armazenado.

## Decisões de projeto

Uma decisão importante foi separar **disponibilidade** de **agendamento**. A disponibilidade descreve quando um terapeuta pode atender; o agendamento associa um paciente e um consultório a um horário específico dentro de um semestre.

Outra decisão foi manter os agendamentos organizados por dia da semana, horário e semestre. Esse modelo representa uma agenda semanal recorrente e evita cadastrar separadamente cada ocorrência do atendimento no calendário.

Os estados internos dos pacientes são armazenados em inglês (`waiting`, `assigned`, `finished`) e traduzidos na interface. Assim, a aplicação mantém valores internos consistentes e apresenta os textos em português para o usuário.

## Segurança e validações

- As páginas internas utilizam autenticação por sessão.
- As senhas são armazenadas como hashes, não como texto puro.
- O servidor valida campos obrigatórios, disponibilidades e conflitos de agendamento.
- As credenciais de demonstração são públicas neste README e não devem ser reutilizadas para uma instalação real.

## Possíveis melhorias futuras

- Melhorar o controle de acesso e restringir ações administrativas caso o sistema passe a ter diferentes tipos de usuário.
- Criar relatórios e indicadores adicionais.
- Aprimorar a acessibilidade e os testes automatizados.
- Avaliar regras para exceções de calendário, feriados e remanejamentos pontuais.
- Implementar a funcionalidade de alteração de senha.

## Projeto final do CS50

Este sistema foi desenvolvido como projeto final do CS50, aplicando conceitos de desenvolvimento web, Python, Flask, SQL, bancos de dados relacionais, autenticação, HTML, CSS e JavaScript em uma aplicação prática de organização de agendamentos.
